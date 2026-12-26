"""Controller layer: translates HTTP inputs into service calls and JSON responses."""

from __future__ import annotations

from typing import Any

from backend.errors import AppError, ValidationError
from backend.services.auth_service import AuthService


def _require_str(payload: dict[str, Any], key: str, default: str = "") -> str:
    value = payload.get(key, default)
    if value is None:
        return default
    if not isinstance(value, str):
        raise ValidationError(f"{key} must be text.", field=key)
    return value


def extract_bearer_token(auth_header: str | None) -> str | None:
    if not auth_header:
        return None
    parts = auth_header.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip() or None
    return None


class AuthController:
    """Handles request/response orchestration for auth API endpoints."""

    def __init__(self, auth_service: AuthService):
        self.auth_service = auth_service

    def health(self) -> tuple[int, dict[str, Any]]:
        return 200, {"status": "ok"}

    def register(self, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        try:
            user = self.auth_service.register(
                username=_require_str(payload, "username"),
                gmail=_require_str(payload, "gmail"),
                phone=_require_str(payload, "phone"),
                country_code=_require_str(payload, "countryCode"),
                password=_require_str(payload, "password"),
                confirm_password=_require_str(payload, "confirmPassword"),
            )
            return 201, {
                "message": "Account created successfully.",
                "user": user,
            }
        except AppError as err:
            return err.status_code, err.to_dict()

    def login(self, payload: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        try:
            result = self.auth_service.login(
                username=_require_str(payload, "username"),
                password=_require_str(payload, "password"),
            )
            return 200, {
                "message": "Login successful.",
                **result,
            }
        except AppError as err:
            return err.status_code, err.to_dict()

    def me(self, auth_header: str | None) -> tuple[int, dict[str, Any]]:
        try:
            token = extract_bearer_token(auth_header)
            user = self.auth_service.get_current_user(token)
            return 200, {"user": user}
        except AppError as err:
            return err.status_code, err.to_dict()

    def logout(self, auth_header: str | None) -> tuple[int, dict[str, Any]]:
        token = extract_bearer_token(auth_header)
        self.auth_service.logout(token)
        return 200, {"message": "Logged out."}
