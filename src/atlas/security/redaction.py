"""Secret redaction helpers used in logs, traces, errors and exports."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

REDACTED = "***REDACTED***"

_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)(authorization\s*[:=]\s*(?:bearer\s+)?)[^\s,;\"']+"),
    re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-+/=]{8,}"),
    re.compile(r"\bhf_[A-Za-z0-9]{10,}\b"),
    re.compile(r"\boc_sk_[A-Za-z0-9_\-]{6,}\b"),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{10,}\b"),
    re.compile(r"(?i)((?:api[_-]?key|token|secret|password|passwd|access[_-]?token)\s*[=:]\s*[\"']?)[^\s&\"',;}]+"),
)

_SENSITIVE_KEY_PARTS = ("token", "key", "secret", "password", "passwd", "authorization", "credential")


def redact_text(text: str, secrets: Iterable[str] | None = None) -> str:
    """Replace secret-looking values in ``text`` with a redaction marker."""

    result = str(text)
    if secrets:
        for secret in secrets:
            if secret and len(secret) >= 4:
                result = result.replace(secret, REDACTED)
    for pattern in _PATTERNS:
        if pattern.groups:
            result = pattern.sub(lambda m: m.group(1) + REDACTED, result)
        else:
            result = pattern.sub(REDACTED, result)
    return result


def redact_value(value: Any, secrets: Iterable[str] | None = None) -> Any:
    """Recursively redact mappings/lists by key name and string content."""

    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            key_str = str(key)
            if any(part in key_str.lower() for part in _SENSITIVE_KEY_PARTS):
                redacted[key_str] = REDACTED
            else:
                redacted[key_str] = redact_value(item, secrets)
        return redacted
    if isinstance(value, (list, tuple)):
        return [redact_value(item, secrets) for item in value]
    if isinstance(value, str):
        return redact_text(value, secrets)
    return value
