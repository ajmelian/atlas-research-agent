"""Evaluation runner: 20 questions, checkpointing, resumption and separate submission."""

from __future__ import annotations

import time
from collections.abc import Callable, Iterator
from typing import Any

from ..agent import AtlasAgent, TaskResult
from ..config import Settings, redacted_summary
from ..gaia.client import GaiaClient
from ..gaia.schemas import AnswerItem, SubmissionRequest, build_submission
from .store import RunStore, utc_now

TERMINAL_STATES = {"completed", "failed", "cancelled"}
AgentRunner = Callable[..., TaskResult]


class EvaluationError(RuntimeError):
    pass


class EvaluationRunner:
    def __init__(
        self,
        settings: Settings,
        client: GaiaClient,
        store: RunStore | None = None,
        *,
        agent_runner: AgentRunner | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.settings = settings
        self.client = client
        self.store = store or RunStore(settings.run_dir)
        self.agent_runner = agent_runner
        self.clock = clock

    def _run_agent(self, record: dict[str, Any], run_id: str) -> TaskResult:
        task_id = str(record["task_id"])
        question = str(record["question"])
        file_name = str(record.get("file_name") or "")
        if self.agent_runner is not None:
            return self.agent_runner(task_id=task_id, question=question, file_name=file_name, run_id=run_id)
        agent = AtlasAgent(self.settings, self.client)
        return agent.run(
            task_id,
            question,
            file_name=file_name,
            run_id=run_id,
            trace_path=self.store.trace_path(run_id, task_id),
        )

    def _prepare_run(
        self,
        *,
        run_id: str | None,
        force: bool,
        force_task_ids: set[str] | None,
    ) -> tuple[dict[str, Any], dict[str, dict[str, Any]], set[str]]:
        if run_id is None:
            questions = [question.to_dict() for question in self.client.get_questions()]
            if not questions:
                raise EvaluationError("La API no devolvió preguntas; no se puede iniciar la evaluación")
            warnings: list[str] = []
            if len(questions) != 20:
                warnings.append(
                    f"La API devolvió {len(questions)} preguntas en lugar de 20; no se fabrican preguntas ausentes"
                )
            run = self.store.create_run(questions, redacted_summary(self.settings), warnings=warnings)
        else:
            run = self.store.load_run(run_id)
            self.store.reset_running(run_id)
        records = self.store.load_tasks(str(run["run_id"]), run)
        forced: set[str] = set()
        if force:
            forced.update(str(task_id) for task_id in run["order"])
        if force_task_ids:
            forced.update(task_id for task_id in force_task_ids if task_id in run["order"])
        return run, records, forced

    def iter_run(
        self,
        *,
        run_id: str | None = None,
        force: bool = False,
        force_task_ids: set[str] | None = None,
    ) -> Iterator[dict[str, Any]]:
        """Yield progress events after every state change; resumable and atomic per task."""

        run, records, forced = self._prepare_run(run_id=run_id, force=force, force_task_ids=force_task_ids)
        current_run_id = str(run["run_id"])
        run["status"] = "running"
        self.store.save_run(run)
        order = [str(task_id) for task_id in run["order"]]
        total = len(order)
        for index, task_id in enumerate(order, start=1):
            record = records.get(task_id) or self.store.load_task(current_run_id, task_id)
            if record is None:
                raise EvaluationError(f"Falta el registro persistido de la tarea {task_id}")
            is_forced = task_id in forced
            if record.get("status") in TERMINAL_STATES and not is_forced:
                yield self._event("task_skipped", current_run_id, record, index, total)
                continue

            if record.get("status") in TERMINAL_STATES and is_forced:
                record.setdefault("attempts", []).append(self.store.snapshot_attempt(record))
            record["attempt"] = int(record.get("attempt", 0)) + 1
            record["status"] = "running"
            record["answer"] = ""
            record["raw_answer"] = ""
            record["error"] = ""
            record["errors"] = []
            record["tools_used"] = []
            record["evidence"] = []
            record["validation_issues"] = []
            record["adjustments"] = []
            record["tokens_input"] = None
            record["tokens_output"] = None
            record["cost_usd"] = None
            record["retries"] = 0
            record["steps"] = 0
            record["duration_s"] = None
            record["started_at"] = utc_now()
            record["finished_at"] = None
            self.store.save_task(current_run_id, record)
            yield self._event("task_started", current_run_id, record, index, total)

            try:
                result = self._run_agent(record, current_run_id)
            except Exception as exc:  # isolate every task failure
                result = TaskResult(
                    task_id=task_id,
                    status="failed",
                    answer="",
                    error=f"{type(exc).__name__}: {exc}"[:1000],
                )

            finished_at = utc_now()
            record["status"] = result.status if result.status in TERMINAL_STATES else "failed"
            record["answer"] = result.answer if record["status"] == "completed" else ""
            record["raw_answer"] = result.raw_answer
            record["error"] = result.error
            record["errors"] = [result.error] if result.error else []
            record["tools_used"] = list(result.tools_used)
            record["steps"] = result.steps
            record["duration_s"] = result.duration_s
            record["retries"] = result.retries
            record["tokens_input"] = result.tokens_input
            record["tokens_output"] = result.tokens_output
            record["cost_usd"] = result.cost_usd
            record["evidence"] = list(result.evidence)
            record["validation_issues"] = list(result.validation_issues)
            record["adjustments"] = list(result.adjustments)
            record["finished_at"] = finished_at
            self.store.save_task(current_run_id, record)
            yield self._event("task_finished", current_run_id, record, index, total)

        tasks = self.store.load_tasks(current_run_id, run)
        failed = sum(1 for item in tasks.values() if item.get("status") == "failed")
        completed = sum(1 for item in tasks.values() if item.get("status") == "completed")
        run = self.store.load_run(current_run_id)
        run["status"] = "completed_with_errors" if failed else "completed"
        self.store.save_run(run)
        yield {
            "event": "run_finished",
            "run_id": current_run_id,
            "total": total,
            "completed": completed,
            "failed": failed,
            "run_status": run["status"],
            "warnings": run.get("warnings", []),
        }

    def run(self, **kwargs: Any) -> dict[str, Any]:
        last: dict[str, Any] = {}
        for event in self.iter_run(**kwargs):
            last = event
        return last

    @staticmethod
    def _event(event: str, run_id: str, record: dict[str, Any], index: int, total: int) -> dict[str, Any]:
        return {
            "event": event,
            "run_id": run_id,
            "task_id": record.get("task_id"),
            "task_status": record.get("status"),
            "index": index,
            "total": total,
            "record": record,
        }


def build_submission_from_store(
    store: RunStore,
    run_id: str,
    *,
    username: str | None,
    space_id: str | None,
    allow_incomplete: bool = False,
) -> SubmissionRequest:
    """Build the official payload from persisted answers without recalculation."""

    run = store.load_run(run_id)
    records = store.load_tasks(run_id, run)
    order = [str(task_id) for task_id in run.get("order", [])]
    missing = [task_id for task_id in order if task_id not in records]
    if missing:
        raise ValueError("La ejecución no tiene registros para todas las tareas")
    non_terminal = [task_id for task_id in order if records[task_id].get("status") not in TERMINAL_STATES]
    if non_terminal and not allow_incomplete:
        raise ValueError(
            f"Hay {len(non_terminal)} tareas sin estado terminal; completa la evaluación o confirma el envío parcial"
        )
    answers = [
        AnswerItem(task_id=task_id, submitted_answer=str(records[task_id].get("answer") or "")) for task_id in order
    ]
    return build_submission(username, space_id, answers)


def load_run_snapshot(store: RunStore, run_id: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    run = store.load_run(run_id)
    records = store.load_tasks(run_id, run)
    ordered = [records[task_id] for task_id in run.get("order", []) if task_id in records]
    return run, ordered


__all__ = [
    "EvaluationError",
    "EvaluationRunner",
    "TERMINAL_STATES",
    "build_submission_from_store",
    "load_run_snapshot",
]
