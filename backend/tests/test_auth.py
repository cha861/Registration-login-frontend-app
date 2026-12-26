"""End-to-end tests for Repository, Service, Controller, and HTTP server."""

from __future__ import annotations

import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database import Database
from backend.errors import ConflictError, UnauthorizedError, ValidationError
from backend.repositories.user_repository import UserRepository
from backend.server import create_server
from backend.services.auth_service import AuthService


class LayeredAuthTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "test_users.db"
        self.db = Database(self.db_path)
        self.repo = UserRepository(self.db)
        self.service = AuthService(self.repo)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_register_hashes_password_and_persists_in_db(self) -> None:
        user = self.service.register(
            username="maya.lin",
            gmail="Maya.Lin@gmail.com",
            country_code="+91",
            phone="98765 43210",
            password="StrongPassword@1",
            confirm_password="StrongPassword@1",
        )
        self.assertEqual(user["username"], "maya.lin")
        self.assertEqual(user["gmail"], "maya.lin@gmail.com")
        self.assertEqual(user["phone"], "+91 98765 43210")
        self.assertNotIn("password_hash", user)

        stored = self.repo.find_by_username("MAYA.LIN")
        self.assertIsNotNone(stored)
        self.assertNotEqual(stored["password_hash"], "StrongPassword@1")
        self.assertTrue(stored["password_hash"].startswith("pbkdf2_sha256$"))

    def test_register_rejects_invalid_and_duplicate_inputs(self) -> None:
        with self.assertRaises(ValidationError) as ctx:
            self.service.register(
                username="maya",
                gmail="maya@yahoo.com",
                phone="9876543210",
                password="Password@1",
                confirm_password="Password@1",
            )
        self.assertEqual(ctx.exception.field, "gmail")

        self.service.register(
            username="maya",
            gmail="maya@gmail.com",
            phone="9876543210",
            password="Password@1",
            confirm_password="Password@1",
        )
        with self.assertRaises(ConflictError) as ctx:
            self.service.register(
                username="Maya",
                gmail="other@gmail.com",
                phone="9876543210",
                password="Password@1",
                confirm_password="Password@1",
            )
        self.assertEqual(ctx.exception.field, "username")

        with self.assertRaises(ConflictError) as ctx:
            self.service.register(
                username="otheruser",
                gmail="MAYA@gmail.com",
                phone="9876543210",
                password="Password@1",
                confirm_password="Password@1",
            )
        self.assertEqual(ctx.exception.field, "gmail")

    def test_login_session_lookup_and_logout(self) -> None:
        self.service.register(
            username="alex_01",
            gmail="alex01@gmail.com",
            country_code="+1",
            phone="5551234567",
            password="SecretPassword@9",
            confirm_password="SecretPassword@9",
        )

        with self.assertRaises(UnauthorizedError) as ctx:
            self.service.login(username="alex_01", password="WrongPassword")
        self.assertEqual(ctx.exception.field, "password")

        result = self.service.login(username="alex_01", password="SecretPassword@9")
        token = result["token"]
        me = self.service.get_current_user(token)
        self.assertEqual(me["username"], "alex_01")

        self.service.logout(token)
        with self.assertRaises(UnauthorizedError):
            self.service.get_current_user(token)


class HttpServerIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmpdir.name) / "api_users.db"
        self.server = create_server(host="127.0.0.1", port=0, db_path=self.db_path)
        self.port = self.server.server_port
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.tmpdir.cleanup()

    def _request(
        self,
        method: str,
        path: str,
        body: dict | None = None,
        token: str | None = None,
    ) -> tuple[int, dict]:
        headers = {}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(data))
        if token:
            headers["Authorization"] = f"Bearer {token}"

        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request(method, path, body=data, headers=headers)
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw)
        finally:
            conn.close()

    def test_full_auth_flow_and_static_security(self) -> None:
        status, health = self._request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(health["status"], "ok")

        status, created = self._request(
            "POST",
            "/api/register",
            {
                "username": "sam.k",
                "gmail": "sam.k@gmail.com",
                "countryCode": "+91",
                "phone": "9876543210",
                "password": "SafePassword!2",
                "confirmPassword": "SafePassword!2",
            },
        )
        self.assertEqual(status, 201)
        self.assertEqual(created["user"]["username"], "sam.k")

        # Duplicate registration returns 409
        status, dup = self._request(
            "POST",
            "/api/register",
            {
                "username": "sam.k",
                "gmail": "sam2@gmail.com",
                "countryCode": "+91",
                "phone": "9876543210",
                "password": "SafePassword!2",
                "confirmPassword": "SafePassword!2",
            },
        )
        self.assertEqual(status, 409)
        self.assertEqual(dup["field"], "username")

        # Login returns token
        status, logged_in = self._request(
            "POST",
            "/api/login",
            {"username": "sam.k", "password": "SafePassword!2"},
        )
        self.assertEqual(status, 200)
        token = logged_in["token"]

        # /api/me verifies session token
        status, me = self._request("GET", "/api/me", token=token)
        self.assertEqual(status, 200)
        self.assertEqual(me["user"]["gmail"], "sam.k@gmail.com")

        # Logout revokes token
        status, _ = self._request("POST", "/api/logout", token=token)
        self.assertEqual(status, 200)
        status, _ = self._request("GET", "/api/me", token=token)
        self.assertEqual(status, 401)

        # Ensure backend source and db files cannot be fetched over HTTP
        status, _ = self._request("GET", "/backend/server.py")
        self.assertEqual(status, 404)
        status, _ = self._request("GET", "/backend/data/users.db")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
