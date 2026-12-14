"""Atomic local persistence for evaluation runs."""

from __future__ import annotations

import json
import os
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..security.path_guard import ensure_within, safe_filename


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def new_run_id() -> str:
    return f"{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:8]}"


class RunStore:
    """File-based run store: one JSON file per task plus run metadata."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def run_dir(self, run_id: str) -> Path:
        safe_run = safe_filename(run_id, fallback="run")
        if safe_run != run_id:
            # Reject path-like run ids instead of silently rewriting them.
            if "/" in run_id or "\\" in run_id or ".." in run_id:
                raise ValueError("run_id inválido")
        path = ensure_within(self.base_dir, Path(safe_run))
        path.mkdir(parents=True, exist_ok=True)
        (path / "tasks").mkdir(exist_ok=True)
        (path / "traces").mkdir(exist_ok=True)
        (path / "exports").mkdir(exist_ok=True)
        return path

    @staticmethod
    def _atomic_write_json(path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
        try:
            with tmp.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2, default=str)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)

    @staticmethod
    def _read_json(path: Path) -> Any:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def create_run(
        self,
        questions: list[dict[str, Any]],
        config_summary: dict[str, Any],
        *,
        run_id: str | None = None,
        warnings: list[str] | None = None,
    ) -> dict[str, Any]:
        run_id = run_id or new_run_id()
        directory = self.run_dir(run_id)
        if (directory / "run.json").exists():
            raise FileExistsError(f"La ejecución {run_id} ya existe")
        now = utc_now()
        order = [str(item["task_id"]) for item in questions]
        run = {
            "run_id": run_id,
            "created_at": now,
            "updated_at": now,
            "status": "running",
            "config_summary": config_summary,
            "questions": questions,
            "order": order,
            "warnings": warnings or [],
        }
        self.save_run(run)
        for question in questions:
            record = self._base_record(question, now)
            self.save_task(run_id, record)
        return run

    @staticmethod
    def _base_record(question: dict[str, Any], now: str) -> dict[str, Any]:
        return {
            "task_id": str(question["task_id"]),
            "question": question.get("question", ""),
            "level": str(question.get("Level", question.get("level", ""))),
            "file_name": question.get("file_name", "") or "",
            "status": "pending",
            "answer": "",
            "raw_answer": "",
            "error": "",
            "errors": [],
            "tools_used": [],
            "steps": 0,
            "duration_s": None,
            "retries": 0,
            "tokens_input": None,
            "tokens_output": None,
            "cost_usd": None,
            "evidence": [],
            "validation_issues": [],
            "adjustments": [],
            "started_at": None,
            "finished_at": None,
            "attempts": [],
            "attempt": 0,
        }

    def save_run(self, run: dict[str, Any]) -> None:
        run = dict(run)
        run["updated_at"] = utc_now()
        self._atomic_write_json(self.run_dir(str(run["run_id"])) / "run.json", run)

    def load_run(self, run_id: str) -> dict[str, Any]:
        path = self.run_dir(run_id) / "run.json"
        if not path.exists():
            raise FileNotFoundError(f"Ejecución no encontrada: {run_id}")
        return self._read_json(path)

    def list_runs(self) -> list[dict[str, Any]]:
        runs: list[dict[str, Any]] = []
        for child in self.base_dir.iterdir():
            run_file = child / "run.json"
            if run_file.is_file():
                try:
                    runs.append(self._read_json(run_file))
                except Exception:
                    continue
        return sorted(runs, key=lambda run: str(run.get("created_at", "")), reverse=True)

    def latest_run_id(self) -> str | None:
        runs = self.list_runs()
        return str(runs[0]["run_id"]) if runs else None

    def _task_file(self, run_id: str, task_id: str) -> Path:
        directory = self.run_dir(run_id)
        return directory / "tasks" / f"{safe_filename(task_id, fallback='task')}.json"

    def trace_path(self, run_id: str, task_id: str) -> Path:
        directory = self.run_dir(run_id)
        return directory / "traces" / f"{safe_filename(task_id, fallback='task')}.jsonl"

    def save_task(self, run_id: str, record: dict[str, Any]) -> None:
        self._atomic_write_json(self._task_file(run_id, str(record["task_id"])), record)

    def load_task(self, run_id: str, task_id: str) -> dict[str, Any] | None:
        path = self._task_file(run_id, task_id)
        if not path.exists():
            return None
        return self._read_json(path)

    def load_tasks(self, run_id: str, run: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
        run = run or self.load_run(run_id)
        records: dict[str, dict[str, Any]] = {}
        for task_id in run.get("order", []):
            record = self.load_task(run_id, str(task_id))
            if record is not None:
                records[str(task_id)] = record
        return records

    def reset_running(self, run_id: str) -> int:
        """Tasks left in 'running' state after an interruption become pending again."""

        run = self.load_run(run_id)
        reset = 0
        for record in self.load_tasks(run_id, run).values():
            if record.get("status") == "running":
                record["status"] = "pending"
                record["error"] = "Ejecución interrumpida; tarea marcada como pendiente para reanudar"
                record["errors"] = list(record.get("errors") or []) + [record["error"]]
                record["finished_at"] = None
                self.save_task(run_id, record)
                reset += 1
        return reset

    def snapshot_attempt(self, record: dict[str, Any]) -> dict[str, Any]:
        return {
            "attempt": record.get("attempt", 0),
            "status": record.get("status"),
            "answer": record.get("answer", ""),
            "raw_answer": record.get("raw_answer", ""),
            "error": record.get("error", ""),
            "duration_s": record.get("duration_s"),
            "tokens_input": record.get("tokens_input"),
            "tokens_output": record.get("tokens_output"),
            "cost_usd": record.get("cost_usd"),
            "tools_used": list(record.get("tools_used") or []),
            "started_at": record.get("started_at"),
            "finished_at": record.get("finished_at"),
        }


__all__ = ["RunStore", "new_run_id", "utc_now"]
