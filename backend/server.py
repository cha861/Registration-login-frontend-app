"""Entry point: wires Controller -> Service -> Repository -> Database and serves HTTP."""

from __future__ import annotations

import json
import mimetypes
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.controllers.auth_controller import AuthController
from backend.database import DEFAULT_DB_PATH, Database
from backend.repositories.user_repository import UserRepository
from backend.services.auth_service import AuthService

MAX_BODY_BYTES = 16 * 1024  # 16 KB cap for auth JSON payloads
PUBLIC_FILES = {"index.html", "login.html", "styles.css", "app.js"}
PUBLIC_DIR = (PROJECT_ROOT / "assets").resolve()


def build_controller(db_path: str | Path = DEFAULT_DB_PATH) -> AuthController:
    """Explicit dependency wiring: Database -> Repository -> Service -> Controller."""
    db = Database(db_path)
    user_repository = UserRepository(db)
    auth_service = AuthService(user_repository)
    return AuthController(auth_service)


def make_handler(controller: AuthController) -> type[BaseHTTPRequestHandler]:
    class AuthRequestHandler(BaseHTTPRequestHandler):
        server_version = "SolacePythonBackend/1.0"

        def _send_json(self, status_code: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict[str, Any] | None:
            length_header = self.headers.get("Content-Length")
            if length_header is None:
                self._send_json(411, {"error": "Content-Length header is required."})
                return None
            try:
                content_length = int(length_header)
            except ValueError:
                self._send_json(400, {"error": "Invalid Content-Length header."})
                return None
            if content_length < 0 or content_length > MAX_BODY_BYTES:
                self._send_json(413, {"error": "Request body is too large."})
                return None

            raw = self.rfile.read(content_length)
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(400, {"error": "Request body must be valid JSON."})
                return None

            if not isinstance(parsed, dict):
                self._send_json(400, {"error": "JSON payload must be an object."})
                return None
            return parsed

        def _serve_static(self, raw_path: str) -> None:
            if raw_path == "/":
                target = PROJECT_ROOT / "index.html"
            else:
                rel = raw_path.lstrip("/")
                if rel in PUBLIC_FILES:
                    target = PROJECT_ROOT / rel
                elif rel.startswith("assets/"):
                    candidate = (PROJECT_ROOT / rel).resolve()
                    try:
                        candidate.relative_to(PUBLIC_DIR)
                    except ValueError:
                        self._send_json(403, {"error": "Forbidden."})
                        return
                    target = candidate
                else:
                    self._send_json(404, {"error": "Not found."})
                    return

            if not target.is_file():
                self._send_json(404, {"error": "Not found."})
                return

            content_type, _ = mimetypes.guess_type(str(target))
            if not content_type:
                content_type = "application/octet-stream"
            data = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8" if content_type.startswith("text/") or content_type == "application/javascript" else content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path == "/api/health":
                status, payload = controller.health()
                self._send_json(status, payload)
                return
            if path == "/api/me":
                status, payload = controller.me(self.headers.get("Authorization"))
                self._send_json(status, payload)
                return
            if path.startswith("/api/"):
                self._send_json(404, {"error": "API endpoint not found."})
                return
            self._serve_static(path)

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path == "/api/register":
                payload = self._read_json_body()
                if payload is None:
                    return
                status, response = controller.register(payload)
                self._send_json(status, response)
                return
            if path == "/api/login":
                payload = self._read_json_body()
                if payload is None:
                    return
                status, response = controller.login(payload)
                self._send_json(status, response)
                return
            if path == "/api/logout":
                status, response = controller.logout(self.headers.get("Authorization"))
                self._send_json(status, response)
                return
            self._send_json(404, {"error": "API endpoint not found."})

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            sys.stdout.write(f"[backend] {self.address_string()} - {format % args}\n")

    return AuthRequestHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> ThreadingHTTPServer:
    controller = build_controller(db_path)
    return ThreadingHTTPServer((host, port), make_handler(controller))


def main() -> None:
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    db_path = Path(os.environ.get("DB_PATH", str(DEFAULT_DB_PATH)))

    server = create_server(host=host, port=port, db_path=db_path)
    print(f"Solace backend running at http://{host}:{port}")
    print(f"SQLite database: {db_path}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
