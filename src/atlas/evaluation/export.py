"""Export evaluation runs to JSON, CSV and XLSX without secrets."""

from __future__ import annotations

import csv
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..observability.usage import NO_DATA
from .runner import load_run_snapshot
from .store import RunStore

EXPORT_COLUMNS = (
    "task_id",
    "status",
    "answer",
    "tools_used",
    "duration_s",
    "steps",
    "retries",
    "errors",
    "tokens_input",
    "tokens_output",
    "cost_usd",
)


def _fmt(value: Any) -> Any:
    return NO_DATA if value is None else value


def rows_for_export(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for record in records:
        rows.append(
            {
                "task_id": record.get("task_id", ""),
                "status": record.get("status", ""),
                "answer": record.get("answer", ""),
                "tools_used": ", ".join(record.get("tools_used") or []),
                "duration_s": _fmt(record.get("duration_s")),
                "steps": record.get("steps", 0),
                "retries": record.get("retries", 0),
                "errors": " | ".join(record.get("errors") or []),
                "tokens_input": _fmt(record.get("tokens_input")),
                "tokens_output": _fmt(record.get("tokens_output")),
                "cost_usd": _fmt(record.get("cost_usd")),
            }
        )
    return rows


def export_results(store: RunStore, run_id: str, fmt: str = "json") -> Path:
    fmt = (fmt or "json").lower().strip()
    if fmt not in {"json", "csv", "xlsx"}:
        raise ValueError("Formato de exportación no soportado; usa json, csv o xlsx")
    run, records = load_run_snapshot(store, run_id)
    out_dir = store.run_dir(run_id) / "exports"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    rows = rows_for_export(records)
    if fmt == "json":
        path = out_dir / f"results_{stamp}.json"
        payload = {
            "run": {
                "run_id": run.get("run_id"),
                "created_at": run.get("created_at"),
                "updated_at": run.get("updated_at"),
                "status": run.get("status"),
                "config_summary": run.get("config_summary", {}),
                "warnings": run.get("warnings", []),
            },
            "tasks": [
                {
                    "task_id": record.get("task_id"),
                    "status": record.get("status"),
                    "answer": record.get("answer", ""),
                    "tools_used": record.get("tools_used", []),
                    "duration_s": record.get("duration_s"),
                    "steps": record.get("steps"),
                    "retries": record.get("retries"),
                    "errors": record.get("errors", []),
                    "tokens_input": record.get("tokens_input"),
                    "tokens_output": record.get("tokens_output"),
                    "cost_usd": record.get("cost_usd"),
                    "evidence": record.get("evidence", []),
                    "adjustments": record.get("adjustments", []),
                    "started_at": record.get("started_at"),
                    "finished_at": record.get("finished_at"),
                }
                for record in records
            ],
        }
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        return path
    if fmt == "csv":
        path = out_dir / f"results_{stamp}.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(EXPORT_COLUMNS))
            writer.writeheader()
            writer.writerows(rows)
        return path
    import pandas as pd

    path = out_dir / f"results_{stamp}.xlsx"
    pd.DataFrame(rows, columns=list(EXPORT_COLUMNS)).to_excel(path, index=False, engine="openpyxl")
    return path


__all__ = ["EXPORT_COLUMNS", "export_results", "rows_for_export"]
