"""Client and schemas for the official GAIA evaluation API."""

from .client import DownloadedFile, GaiaClient
from .errors import (
    GaiaAccessDeniedError,
    GaiaAPIError,
    GaiaConnectionError,
    GaiaError,
    GaiaFileTooLargeError,
    GaiaNotFoundError,
    GaiaRetriesExhausted,
    GaiaServerError,
    GaiaTimeoutError,
    GaiaValidationError,
)
from .schemas import (
    AnswerItem,
    Question,
    SchemaError,
    ScoreResponse,
    SubmissionRequest,
    build_agent_code,
    build_submission,
)

__all__ = [
    "AnswerItem",
    "DownloadedFile",
    "GaiaAPIError",
    "GaiaAccessDeniedError",
    "GaiaClient",
    "GaiaConnectionError",
    "GaiaError",
    "GaiaFileTooLargeError",
    "GaiaNotFoundError",
    "GaiaRetriesExhausted",
    "GaiaServerError",
    "GaiaTimeoutError",
    "GaiaValidationError",
    "Question",
    "SchemaError",
    "ScoreResponse",
    "SubmissionRequest",
    "build_agent_code",
    "build_submission",
]
