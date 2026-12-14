"""Shared helpers for tool responses."""

from __future__ import annotations

import json
from typing import Any

from ..prompts import wrap_untrusted


def to_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, default=str)


def tool_ok(data: dict[str, Any]) -> str:
    return to_json({"ok": True, **data})


def tool_error(error: Exception | str, *, error_type: str = "tool_error", retryable: bool = False, **extra: Any) -> str:
    message = str(error)
    return to_json({"ok": False, "error_type": error_type, "error": message, "retryable": retryable, **extra})


def untrusted_json(source: str, data: Any) -> str:
    return wrap_untrusted(source, to_json(data))


def clip(text: str, max_chars: int) -> tuple[str, bool]:
    if len(text) <= max_chars:
        return text, False
    return text[:max_chars], True
