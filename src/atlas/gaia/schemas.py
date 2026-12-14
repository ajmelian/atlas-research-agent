"""Typed schemas for the official Agent Evaluation API (OpenAPI 0.1.0)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

_SPACE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,95}/[A-Za-z0-9][A-Za-z0-9._-]{0,95}$")


class SchemaError(ValueError):
    """Raised when API data does not match the expected contract."""


@dataclass(frozen=True)
class Question:
    task_id: str
    question: str
    level: str
    file_name: str = ""

    @classmethod
    def from_dict(cls, data: Any) -> Question:
        if not isinstance(data, dict):
            raise SchemaError("La pregunta debe ser un objeto JSON")
        for field in ("task_id", "question", "Level"):
            if field not in data:
                raise SchemaError(f"Falta el campo obligatorio '{field}' en la pregunta")
        task_id = data["task_id"]
        question = data["question"]
        level = data["Level"]
        file_name = data.get("file_name", "") or ""
        if not isinstance(task_id, str) or not task_id.strip():
            raise SchemaError("task_id debe ser una cadena no vacía")
        if not isinstance(question, str) or not question.strip():
            raise SchemaError("question debe ser una cadena no vacía")
        if not isinstance(level, (str, int)) or isinstance(level, bool):
            raise SchemaError("Level debe ser una cadena o entero")
        if not isinstance(file_name, str):
            raise SchemaError("file_name debe ser una cadena")
        return cls(task_id=task_id.strip(), question=question, level=str(level), file_name=file_name)

    @property
    def has_file(self) -> bool:
        return bool(self.file_name)

    def to_dict(self) -> dict[str, Any]:
        return {"task_id": self.task_id, "question": self.question, "Level": self.level, "file_name": self.file_name}


@dataclass(frozen=True)
class AnswerItem:
    task_id: str
    submitted_answer: str

    def to_dict(self) -> dict[str, str]:
        return {"task_id": self.task_id, "submitted_answer": str(self.submitted_answer)}


@dataclass(frozen=True)
class SubmissionRequest:
    username: str
    agent_code: str
    answers: list[AnswerItem]

    def to_dict(self) -> dict[str, Any]:
        return {
            "username": self.username,
            "agent_code": self.agent_code,
            "answers": [item.to_dict() for item in self.answers],
        }


@dataclass(frozen=True)
class ScoreResponse:
    username: str
    score: float
    correct_count: int
    total_attempted: int
    message: str
    timestamp: str

    @classmethod
    def from_dict(cls, data: Any) -> ScoreResponse:
        if not isinstance(data, dict):
            raise SchemaError("La respuesta de puntuación debe ser un objeto JSON")
        required = ("username", "score", "correct_count", "total_attempted", "message", "timestamp")
        for field in required:
            if field not in data:
                raise SchemaError(f"Falta el campo '{field}' en la respuesta de puntuación")
        try:
            return cls(
                username=str(data["username"]),
                score=float(data["score"]),
                correct_count=int(data["correct_count"]),
                total_attempted=int(data["total_attempted"]),
                message=str(data["message"]),
                timestamp=str(data["timestamp"]),
            )
        except (TypeError, ValueError) as exc:
            raise SchemaError("Tipos inválidos en la respuesta de puntuación") from exc

    def to_dict(self) -> dict[str, Any]:
        return {
            "username": self.username,
            "score": self.score,
            "correct_count": self.correct_count,
            "total_attempted": self.total_attempted,
            "message": self.message,
            "timestamp": self.timestamp,
        }


def build_agent_code(space_id: str | None) -> str:
    """Build the public Space code URL from SPACE_ID or raise ValueError."""

    if not space_id or not _SPACE_ID_RE.match(space_id.strip()):
        raise ValueError("SPACE_ID no disponible o con formato inválido; el envío oficial está deshabilitado")
    return f"https://huggingface.co/spaces/{space_id.strip()}/tree/main"


def build_submission(username: str | None, space_id: str | None, answers: list[AnswerItem]) -> SubmissionRequest:
    if not username or not username.strip():
        raise ValueError("Se requiere un usuario autenticado de Hugging Face para enviar")
    agent_code = build_agent_code(space_id)
    if not answers:
        raise ValueError("No hay respuestas para enviar")
    return SubmissionRequest(username=username.strip(), agent_code=agent_code, answers=answers)
