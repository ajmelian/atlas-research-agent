"""Typed errors for the GAIA evaluation API client."""

from __future__ import annotations

from ..security.redaction import redact_text


class GaiaError(Exception):
    """Base error for the GAIA API."""

    def __init__(self, message: str, *, retryable: bool = False, status_code: int | None = None) -> None:
        super().__init__(redact_text(message))
        self.retryable = retryable
        self.status_code = status_code


class GaiaConnectionError(GaiaError):
    def __init__(self, message: str) -> None:
        super().__init__(message, retryable=True)


class GaiaTimeoutError(GaiaConnectionError):
    pass


class GaiaAPIError(GaiaError):
    pass


class GaiaAccessDeniedError(GaiaError):
    def __init__(self, message: str, status_code: int = 403) -> None:
        super().__init__(message, retryable=False, status_code=status_code)


class GaiaNotFoundError(GaiaError):
    def __init__(self, message: str, status_code: int = 404) -> None:
        super().__init__(message, retryable=False, status_code=status_code)


class GaiaValidationError(GaiaError):
    def __init__(self, message: str, status_code: int | None = 422) -> None:
        super().__init__(message, retryable=False, status_code=status_code)


class GaiaServerError(GaiaError):
    def __init__(self, message: str, status_code: int = 500) -> None:
        super().__init__(message, retryable=True, status_code=status_code)


class GaiaRetriesExhausted(GaiaServerError):
    def __init__(self, message: str, *, attempts: int, status_code: int = 503) -> None:
        super().__init__(message, status_code=status_code)
        self.attempts = attempts


class GaiaFileTooLargeError(GaiaValidationError):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=None)
