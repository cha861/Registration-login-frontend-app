"""Domain exceptions raised by the service layer and mapped to HTTP codes."""


class AppError(Exception):
    """Base application error carrying an HTTP status and optional field name."""

    status_code = 400

    def __init__(self, message: str, field: str | None = None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.field = field
        if status_code is not None:
            self.status_code = status_code

    def to_dict(self) -> dict:
        payload = {"error": self.message}
        if self.field:
            payload["field"] = self.field
        return payload


class ValidationError(AppError):
    status_code = 400


class ConflictError(AppError):
    status_code = 409


class UnauthorizedError(AppError):
    status_code = 401
