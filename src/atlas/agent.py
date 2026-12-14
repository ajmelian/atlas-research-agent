"""ATLAS autonomous agent built on smolagents."""

from __future__ import annotations

import re
import time
import uuid
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .config import Settings
from .files import FileManager, TaskContext
from .gaia.client import GaiaClient
from .models import build_model
from .observability.tracing import RunTracer
from .observability.usage import estimate_cost, extract_token_usage
from .prompts import AGENT_INSTRUCTIONS, RECOVERY_TEMPLATE
from .security.executor import code_agent_executor_kwargs
from .security.redaction import redact_text
from .tools.registry import build_task_tools
from .validation import validate_answer

_URL_RE = re.compile(r"https?://[^\s\"'<>)\]]+")


class AgentRunError(RuntimeError):
    """Raised when an agent run cannot produce a result."""


class QuestionTimeoutError(AgentRunError):
    """Raised when a question exceeds its wall-clock budget."""


@dataclass
class TaskResult:
    task_id: str
    status: str
    answer: str = ""
    raw_answer: str = ""
    error: str = ""
    tools_used: list[str] = field(default_factory=list)
    steps: int = 0
    duration_s: float = 0.0
    tokens_input: int | None = None
    tokens_output: int | None = None
    cost_usd: float | None = None
    retries: int = 0
    evidence: list[dict[str, Any]] = field(default_factory=list)
    validation_issues: list[str] = field(default_factory=list)
    adjustments: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _default_agent_factory(
    tools: list[Any],
    model: Any,
    settings: Settings,
    step_callback: Callable[[Any], None],
) -> Any:
    from smolagents import CodeAgent, LogLevel, ToolCallingAgent

    executor_part = code_agent_executor_kwargs(settings)
    common: dict[str, Any] = {
        "tools": tools,
        "model": model,
        "instructions": AGENT_INSTRUCTIONS,
        "max_steps": settings.max_steps,
        "step_callbacks": [step_callback],
        "verbosity_level": LogLevel.ERROR,
        "return_full_result": True,
    }
    if settings.planning_interval:
        common["planning_interval"] = settings.planning_interval
    if settings.agent_type == "tool_calling":
        return ToolCallingAgent(**common)
    return CodeAgent(
        additional_authorized_imports=list(settings.authorized_imports),
        executor_type=settings.executor_type,
        max_print_outputs_length=settings.tool_output_chars,
        **executor_part,
        **common,
    )


class AtlasAgent:
    """Runs one question at a time with tools bound to an isolated workspace."""

    def __init__(
        self,
        settings: Settings,
        client: GaiaClient,
        *,
        agent_factory: Callable[..., Any] | None = None,
        model_factory: Callable[[Settings, str], Any] | None = None,
        tracer: RunTracer | None = None,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self.settings = settings
        self.client = client
        self.agent_factory = agent_factory or _default_agent_factory
        self.model_factory = model_factory or build_model
        self.tracer = tracer
        self.monotonic = monotonic
        self.file_manager = FileManager(settings.run_dir)

    def _task_text(self, context: TaskContext) -> str:
        file_hint = (
            f"Associated file name: {context.file_name} (download it with download_task_file using the task_id above)"
            if context.file_name
            else "Associated file: none"
        )
        return (
            f"Task ID: {context.task_id}\n{file_hint}\n"
            "All file tools operate on the workspace of this task; use relative file paths.\n\n"
            f"Question:\n{context.question}"
        )

    def run(
        self,
        task_id: str,
        question: str,
        *,
        file_name: str = "",
        run_id: str = "single",
        trace_path: Path | None = None,
    ) -> TaskResult:
        started = self.monotonic()
        context = self.file_manager.new_context(run_id, task_id, question, file_name)
        tracer = self.tracer or RunTracer(trace_path, run_id=run_id, task_id=task_id)
        tools_used: list[str] = []
        evidence: list[dict[str, Any]] = []
        tool_errors = 0
        last_step = 0
        tokens_in_total = 0
        tokens_out_total = 0
        tokens_seen = False

        def on_step(step: Any, **_kwargs: Any) -> None:
            nonlocal tool_errors, last_step
            if self.monotonic() - started > self.settings.max_question_time_s:
                raise QuestionTimeoutError(f"Tiempo máximo por pregunta agotado ({self.settings.max_question_time_s}s)")
            step_number = int(getattr(step, "step_number", 0) or 0)
            last_step = max(last_step, step_number)
            calls = getattr(step, "tool_calls", None) or []
            names: list[str] = []
            for call in calls:
                name = str(getattr(call, "name", "") or "")
                if name and name != "final_answer":
                    names.append(name)
                    if name not in tools_used:
                        tools_used.append(name)
            error = getattr(step, "error", None)
            if error is not None:
                tool_errors += 1
            observations = getattr(step, "observations", None)
            urls = sorted(set(_URL_RE.findall(str(observations))))[:10] if observations else []
            entry: dict[str, Any] = {"step": step_number, "tools": names}
            if error is not None:
                entry["error"] = redact_text(str(error))[:300]
            if urls:
                entry["urls"] = urls
            if names or error is not None or urls:
                evidence.append(entry)
                tracer.record("step", **entry)

        try:
            model = self.model_factory(self.settings, f"atlas-{run_id}-{task_id}-{uuid.uuid4().hex[:8]}"[:120])
            tools = build_task_tools(self.settings, context, self.client)
            agent = self.agent_factory(tools, model, self.settings, on_step)

            def execute(task_text: str, *, max_steps: int | None = None) -> str:
                nonlocal tokens_in_total, tokens_out_total, tokens_seen, last_step
                kwargs: dict[str, Any] = {"reset": True, "return_full_result": True}
                if max_steps is not None:
                    kwargs["max_steps"] = max_steps
                result = agent.run(task=task_text, **kwargs)
                tokens_in, tokens_out = extract_token_usage(result)
                if tokens_in is not None or tokens_out is not None:
                    tokens_seen = True
                    tokens_in_total += tokens_in or 0
                    tokens_out_total += tokens_out or 0
                steps = getattr(result, "steps", None)
                if isinstance(steps, list):
                    last_step = max(last_step, len(steps))
                state = getattr(result, "state", "success")
                if state == "max_steps_error":
                    raise AgentRunError("Se agotó el número máximo de pasos sin una respuesta final")
                output = getattr(result, "output", result)
                return str(output).strip() if output is not None else ""

            tracer.record("agent_start", question_chars=len(question), has_file=bool(file_name))
            raw_answer = execute(self._task_text(context))
            validation = validate_answer(question, raw_answer)

            if not validation.valid and self.settings.recovery_enabled:
                remaining = self.settings.max_question_time_s - (self.monotonic() - started)
                if remaining > 5:
                    tracer.record("recovery_start", issues=list(validation.issues))
                    recovery_prompt = RECOVERY_TEMPLATE.format(
                        question=self._task_text(context),
                        issues="; ".join(validation.issues),
                        previous_answer=raw_answer[:1000],
                    )
                    raw_answer = execute(recovery_prompt, max_steps=min(3, self.settings.max_steps))
                    validation = validate_answer(question, raw_answer)

            duration = round(self.monotonic() - started, 3)
            tokens_in_final = tokens_in_total if tokens_seen else None
            tokens_out_final = tokens_out_total if tokens_seen else None
            cost = estimate_cost(
                tokens_in_final,
                tokens_out_final,
                self.settings.price_input_per_mtok,
                self.settings.price_output_per_mtok,
            )
            evidence_urls = sorted({url for item in evidence for url in item.get("urls", [])})
            if evidence_urls:
                evidence.append({"urls_consulted": evidence_urls})
            if not validation.valid:
                message = "Respuesta final inválida: " + "; ".join(validation.issues)
                result = TaskResult(
                    task_id=task_id,
                    status="failed",
                    answer="",
                    raw_answer=validation.normalized_answer,
                    error=message,
                    tools_used=tools_used,
                    steps=last_step,
                    duration_s=duration,
                    tokens_input=tokens_in_final,
                    tokens_output=tokens_out_final,
                    cost_usd=cost,
                    retries=tool_errors,
                    evidence=evidence,
                    validation_issues=list(validation.issues),
                    adjustments=list(validation.adjustments),
                )
            else:
                result = TaskResult(
                    task_id=task_id,
                    status="completed",
                    answer=validation.normalized_answer,
                    raw_answer=raw_answer,
                    tools_used=tools_used,
                    steps=last_step,
                    duration_s=duration,
                    tokens_input=tokens_in_final,
                    tokens_output=tokens_out_final,
                    cost_usd=cost,
                    retries=tool_errors,
                    evidence=evidence,
                    adjustments=list(validation.adjustments),
                )
            tracer.record("agent_finish", status=result.status, duration_s=duration, tools_used=tools_used)
            return result
        except Exception as exc:
            duration = round(self.monotonic() - started, 3)
            if isinstance(exc, QuestionTimeoutError):
                message = str(exc)
            elif isinstance(exc, AgentRunError):
                message = str(exc)
            else:
                message = f"{type(exc).__name__}: {redact_text(str(exc))}"
            tracer.record("agent_error", error=message[:500], duration_s=duration)
            return TaskResult(
                task_id=task_id,
                status="failed",
                answer="",
                error=message[:1000],
                tools_used=tools_used,
                steps=last_step,
                duration_s=duration,
                tokens_input=tokens_in_total if tokens_seen else None,
                tokens_output=tokens_out_total if tokens_seen else None,
                cost_usd=estimate_cost(
                    tokens_in_total if tokens_seen else None,
                    tokens_out_total if tokens_seen else None,
                    self.settings.price_input_per_mtok,
                    self.settings.price_output_per_mtok,
                ),
                retries=tool_errors,
                evidence=evidence,
            )
