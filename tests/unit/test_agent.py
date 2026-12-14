from __future__ import annotations

from types import SimpleNamespace

from atlas.agent import AtlasAgent


def _step(number: int, tools: list[str], observations: str = "", error: Exception | None = None):
    return SimpleNamespace(
        step_number=number,
        tool_calls=[SimpleNamespace(name=name) for name in tools],
        observations=observations,
        error=error,
    )


class FakeAgent:
    def __init__(self, on_step, outputs, state="success", tokens=(100, 50), step=None):
        self.on_step = on_step
        self.outputs = list(outputs)
        self.state = state
        self.tokens = tokens
        self.step = step
        self.calls: list[dict] = []

    def run(self, task: str, reset: bool = True, return_full_result: bool = True, max_steps: int | None = None):
        self.calls.append({"task": task, "max_steps": max_steps})
        self.on_step(self.step or _step(len(self.calls), ["web_search", "final_answer"], "see https://example.org/a"))
        output = self.outputs[min(len(self.calls) - 1, len(self.outputs) - 1)]
        usage = SimpleNamespace(input_tokens=self.tokens[0], output_tokens=self.tokens[1]) if self.tokens else None
        return SimpleNamespace(output=output, state=self.state, token_usage=usage, steps=[1] * len(self.calls))


def _make_agent(make_settings, outputs, **agent_kwargs):
    settings = make_settings(ATLAS_RECOVERY_ENABLED="true")
    holder: dict[str, FakeAgent] = {}

    def factory(tools, model, cfg, on_step):
        agent = FakeAgent(on_step, outputs, **agent_kwargs)
        holder["agent"] = agent
        holder["tools"] = tools
        return agent

    agent = AtlasAgent(
        settings,
        client=SimpleNamespace(),  # type: ignore[arg-type]
        agent_factory=factory,
        model_factory=lambda cfg, session: object(),
    )
    return agent, holder


def test_agent_success_extracts_answer_tools_tokens_and_evidence(make_settings) -> None:
    agent, holder = _make_agent(make_settings, ["  PhD, 1998\n"])
    result = agent.run("t-1", "What acronym and year?", file_name="")
    assert result.status == "completed"
    assert result.answer == "PhD, 1998"
    assert result.tools_used == ["web_search"]
    assert result.tokens_input == 100 and result.tokens_output == 50
    assert result.cost_usd is None  # no prices configured -> "no disponible"
    assert "Task ID: t-1" in holder["agent"].calls[0]["task"]
    assert any(item.get("urls") for item in result.evidence)
    assert {tool.name for tool in holder["tools"]} >= {"web_search", "visit_webpage", "download_task_file"}


def test_agent_cost_is_calculated_when_prices_configured(make_settings) -> None:
    settings = make_settings(ATLAS_PRICE_INPUT_PER_MTOK="0.15", ATLAS_PRICE_OUTPUT_PER_MTOK="0.60")
    holder: dict[str, FakeAgent] = {}

    def factory(tools, model, cfg, on_step):
        holder["agent"] = FakeAgent(on_step, ["42"])
        return holder["agent"]

    agent = AtlasAgent(settings, client=SimpleNamespace(), agent_factory=factory, model_factory=lambda c, s: object())  # type: ignore[arg-type]
    result = agent.run("t-1", "Question?")
    assert result.status == "completed"
    assert result.cost_usd == round((100 * 0.15 + 50 * 0.60) / 1_000_000, 6)


def test_agent_rejects_dirty_output_without_recovery(make_settings) -> None:
    settings = make_settings(ATLAS_RECOVERY_ENABLED="false")
    holder: dict[str, FakeAgent] = {}

    def factory(tools, model, cfg, on_step):
        holder["agent"] = FakeAgent(on_step, ["FINAL ANSWER: 42"])
        return holder["agent"]

    agent = AtlasAgent(settings, client=SimpleNamespace(), agent_factory=factory, model_factory=lambda c, s: object())  # type: ignore[arg-type]
    result = agent.run("t-1", "Question?")
    assert result.status == "failed"
    assert result.answer == ""
    assert any("FINAL ANSWER" in issue for issue in result.validation_issues)
    assert len(holder["agent"].calls) == 1


def test_agent_single_recovery_attempt_can_fix_answer(make_settings) -> None:
    agent, holder = _make_agent(make_settings, ["FINAL ANSWER: 42", "42"])
    result = agent.run("t-1", "Question?")
    assert result.status == "completed"
    assert result.answer == "42"
    assert len(holder["agent"].calls) == 2
    assert holder["agent"].calls[1]["max_steps"] == 3


def test_agent_max_steps_state_becomes_failure(make_settings) -> None:
    agent, _ = _make_agent(make_settings, ["ignored"], state="max_steps_error")
    result = agent.run("t-1", "Question?")
    assert result.status == "failed"
    assert result.answer == ""
    assert "pasos" in result.error


def test_agent_timeout_in_step_callback_becomes_failure(make_settings) -> None:
    settings = make_settings(ATLAS_MAX_QUESTION_TIME_S="10")
    ticks = iter([0.0, 999.0, 999.0, 999.0])

    def factory(tools, model, cfg, on_step):
        return FakeAgent(on_step, ["42"])

    agent = AtlasAgent(
        settings,
        client=SimpleNamespace(),  # type: ignore[arg-type]
        agent_factory=factory,
        model_factory=lambda c, s: object(),
        monotonic=lambda: next(ticks, 999.0),
    )
    result = agent.run("t-1", "Question?")
    assert result.status == "failed"
    assert "Tiempo máximo" in result.error
