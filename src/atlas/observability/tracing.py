"""Per-task JSONL traces with redaction."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..security.redaction import redact_value


class RunTracer:
    """Collects structured events and optionally persists them as JSONL."""

    def __init__(self, path: Path | None = None, *, run_id: str | None = None, task_id: str | None = None) -> None:
        self.path = path
        self.run_id = run_id
        self.task_id = task_id
        self.events: list[dict[str, Any]] = []

    def record(self, event: str, **fields: Any) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "ts": datetime.now(UTC).isoformat(),
            "event": event,
            **({"run_id": self.run_id} if self.run_id else {}),
            **({"task_id": self.task_id} if self.task_id else {}),
            **fields,
        }
        entry = redact_value(entry)
        self.events.append(entry)
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
        return entry
