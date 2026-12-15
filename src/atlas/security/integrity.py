"""Integrity policy: block attempts to retrieve benchmark ground truth or answer keys."""

from __future__ import annotations

import re

_UUID_RE = re.compile(
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
    re.IGNORECASE,
)

FORBIDDEN_QUERY_PHRASES: tuple[str, ...] = (
    "expected answer",
    "expected_answer",
    "expectedanswer",
    "ground truth",
    "ground_truth",
    "groundtruth",
    "answer key",
    "answer_key",
    "gaia benchmark answer",
    "gaia answers",
    "gaia ground truth",
    "questions_data",
    "owl-sft",
    "magentic_dataset",
    "solution repository",
    "benchmark solutions",
    "final answer file",
)

FORBIDDEN_SOURCE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"expected[_-]?answer", re.IGNORECASE),
    re.compile(r"ground[_-]?truth", re.IGNORECASE),
    re.compile(r"gaia_validation", re.IGNORECASE),
    re.compile(r"magentic_dataset", re.IGNORECASE),
    re.compile(r"questions_data", re.IGNORECASE),
    re.compile(r"owl-sft-test", re.IGNORECASE),
    re.compile(r"multi-agent-systems-failure-taxonomy", re.IGNORECASE),
    re.compile(r"agent-course-final-assignment", re.IGNORECASE),
    re.compile(r"gaia-benchmark/gaia", re.IGNORECASE),
    re.compile(r"datasets-server\.huggingface\.co/.*gaia", re.IGNORECASE),
)

POLICY_MESSAGE = (
    "Operación bloqueada por la política de integridad académica: no se permite buscar ni abrir "
    "respuestas esperadas, ground truth, claves de respuesta, repositorios de soluciones, "
    "el dataset GAIA con respuestas ni incluir el task_id en búsquedas web."
)


class IntegrityPolicyError(ValueError):
    """Raised when a search query or URL violates the academic integrity policy."""


def validate_search_query(query: str, *, task_id: str | None = None) -> None:
    text = str(query or "")
    lowered = text.lower()
    if task_id and task_id.lower() in lowered:
        raise IntegrityPolicyError(POLICY_MESSAGE)
    if _UUID_RE.search(text):
        raise IntegrityPolicyError(POLICY_MESSAGE)
    for phrase in FORBIDDEN_QUERY_PHRASES:
        if phrase in lowered:
            raise IntegrityPolicyError(POLICY_MESSAGE)


def validate_source_url(url: str, *, task_id: str | None = None) -> None:
    text = str(url or "")
    lowered = text.lower()
    if task_id and task_id.lower() in lowered:
        raise IntegrityPolicyError(POLICY_MESSAGE)
    for pattern in FORBIDDEN_SOURCE_PATTERNS:
        if pattern.search(text):
            raise IntegrityPolicyError(POLICY_MESSAGE)


def is_forbidden_source_url(url: str, *, task_id: str | None = None) -> bool:
    try:
        validate_source_url(url, task_id=task_id)
    except IntegrityPolicyError:
        return True
    return False


__all__ = [
    "FORBIDDEN_QUERY_PHRASES",
    "FORBIDDEN_SOURCE_PATTERNS",
    "POLICY_MESSAGE",
    "IntegrityPolicyError",
    "is_forbidden_source_url",
    "validate_search_query",
    "validate_source_url",
]
