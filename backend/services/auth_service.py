"""Service layer: validation, password hashing, and authentication rules."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from backend.errors import ConflictError, UnauthorizedError, ValidationError
from backend.repositories.user_repository import UserRepository

USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")
GMAIL_RE = re.compile(r"^[a-z0-9]+([._+-][a-z0-9]+)*@gmail\.com$")
COUNTRY_CODE_RE = re.compile(r"^\+\d{1,4}$")

PBKDF2_ITERATIONS = 200_000
SESSION_TTL_HOURS = 24


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _hash_password(password: str, salt: bytes | None = None) -> str:
    if salt is None:
        salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iter_str, salt_hex, expected_hex = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(expected_hex)
    except (ValueError, TypeError):
        return False

    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(actual, expected)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _public_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": user["id"],
        "username": user["username"],
        "gmail": user["gmail"],
        "phone": user["phone"],
        "created_at": user["created_at"],
    }


class AuthService:
    """Implements registration, login, session lookup, and logout logic."""

    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

    def register(
        self,
        *,
        username: str,
        gmail: str,
        phone: str,
        password: str,
        confirm_password: str,
        country_code: str = "",
    ) -> dict[str, Any]:
        clean_username = self._validate_username(username)
        clean_gmail = self._validate_gmail(gmail)
        clean_phone = self._validate_phone(phone, country_code)
        self._validate_password(password, confirm_password)

        if self.user_repository.find_by_username(clean_username):
            raise ConflictError("That username is already taken.", field="username")
        if self.user_repository.find_by_gmail(clean_gmail):
            raise ConflictError("This Gmail is already registered.", field="gmail")

        created_at = _utc_now().isoformat()
        password_hash = _hash_password(password)

        try:
            user = self.user_repository.create_user(
                username=clean_username,
                gmail=clean_gmail,
                phone=clean_phone,
                password_hash=password_hash,
                created_at=created_at,
            )
        except sqlite3.IntegrityError as exc:
            detail = str(exc).lower()
            if "username" in detail:
                raise ConflictError("That username is already taken.", field="username") from exc
            if "gmail" in detail:
                raise ConflictError("This Gmail is already registered.", field="gmail") from exc
            raise ConflictError("An account with these details already exists.") from exc

        return _public_user(user)

    def login(self, *, username: str, password: str) -> dict[str, Any]:
        clean_username = (username or "").strip()
        if not clean_username:
            raise ValidationError("Please enter your username.", field="username")
        if not password:
            raise ValidationError("Please enter your password.", field="password")

        user = self.user_repository.find_by_username(clean_username)
        if user is None:
            raise UnauthorizedError("Account not found.", field="username")

        if not _verify_password(password, user["password_hash"]):
            raise UnauthorizedError("Incorrect password.", field="password")

        now = _utc_now()
        self.user_repository.delete_expired_sessions(now.isoformat())

        raw_token = secrets.token_urlsafe(32)
        expires_at = (now + timedelta(hours=SESSION_TTL_HOURS)).isoformat()
        self.user_repository.create_session(
            token_hash=_hash_token(raw_token),
            user_id=user["id"],
            created_at=now.isoformat(),
            expires_at=expires_at,
        )

        return {
            "token": raw_token,
            "expires_at": expires_at,
            "user": _public_user(user),
        }

    def get_current_user(self, token: str | None) -> dict[str, Any]:
        if not token:
            raise UnauthorizedError("Authentication token is required.")
        user = self.user_repository.find_user_by_session_token_hash(
            _hash_token(token), _utc_now().isoformat()
        )
        if user is None:
            raise UnauthorizedError("Session is invalid or expired.")
        return _public_user(user)

    def logout(self, token: str | None) -> None:
        if not token:
            return
        self.user_repository.delete_session(_hash_token(token))

    @staticmethod
    def _validate_username(raw: str) -> str:
        val = (raw or "").strip()
        if not val:
            raise ValidationError("Please enter a username.", field="username")
        if len(val) < 3:
            raise ValidationError("Username must be at least 3 characters.", field="username")
        if len(val) > 24:
            raise ValidationError("Username must be 24 characters or fewer.", field="username")
        if not USERNAME_RE.fullmatch(val):
            raise ValidationError(
                "Use letters, numbers, dots, hyphens, or underscores.",
                field="username",
            )
        return val

    @staticmethod
    def _validate_gmail(raw: str) -> str:
        val = (raw or "").strip().lower()
        if not val:
            raise ValidationError("Please enter your Gmail address.", field="gmail")
        if not GMAIL_RE.fullmatch(val):
            raise ValidationError("Please enter a valid @gmail.com address.", field="gmail")
        return val

    @staticmethod
    def _validate_phone(raw_phone: str, raw_country_code: str = "") -> str:
        phone_text = (raw_phone or "").strip()
        digits = re.sub(r"\D", "", phone_text)
        if not digits:
            raise ValidationError("Please enter your phone number.", field="phone")
        if len(digits) < 7 or len(digits) > 15:
            raise ValidationError(
                "Enter a valid phone number (7–15 digits).",
                field="phone",
            )
        code = (raw_country_code or "").strip()
        if code:
            if not COUNTRY_CODE_RE.fullmatch(code):
                raise ValidationError("Enter a valid country code.", field="phone")
            if not phone_text.startswith("+"):
                return f"{code} {phone_text}"
        return phone_text

    @staticmethod
    def _validate_password(password: str, confirm_password: str) -> None:
        if not password:
            raise ValidationError("Please create a password.", field="password")
        if len(password) < 8:
            raise ValidationError(
                "Password must be at least 8 characters.",
                field="password",
            )
        if len(password) > 128:
            raise ValidationError(
                "Password must be 128 characters or fewer.",
                field="password",
            )
        if not confirm_password:
            raise ValidationError("Please confirm your password.", field="confirmPassword")
        if password != confirm_password:
            raise ValidationError("Passwords do not match.", field="confirmPassword")
