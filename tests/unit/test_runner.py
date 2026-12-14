from __future__ import annotations

import pytest

from atlas.agent import TaskResult
from atlas.evaluation import EvaluationRunner, RunStore, build_submission_from_store, export_results, load_run_snapshot
from atlas.gaia import AnswerItem
from atlas.validation import clean_candidate


def _questions(count: int = 20) -> list[dict]:
    return [
        {"task_id": f"task-{index:02d}", "question": f"Synthetic question {index}?", "Level": "1", "file_name": ""}
        for index in range(1, count + 1)
    ]


class FakeClient:
    def __init__(self, questions: list[dict] | None = None):
        self.questions = questions if questions is not None else _questions()
        self.submit_calls = 0

    def get_questions(self):
        from atlas.gaia.schemas import Question

        return [Question.from_dict(item) for item in self.questions]

    def submit(self, submission):
        self.submit_calls += 1
        raise AssertionError("submit must not be called by runner/export")


def _ok_result(task_id: str, answer: str | None = None) -> TaskResult:
    return TaskResult(
        task_id=task_id,
        status="completed",
        answer=answer if answer is not None else f"answer-{task_id}",
        raw_answer=f"answer-{task_id}",
        tools_used=["web_search"],
        steps=2,
        duration_s=0.5,
        tokens_input=100,
        tokens_output=20,
        cost_usd=0.001,
        evidence=[{"step": 1, "tools": ["web_search"], "urls": ["https://example.org"]}],
    )


def test_full_evaluation_runs_all_20_and_never_submits(make_settings) -> None:
    settings = make_settings()
    client = FakeClient()
    calls: list[str] = []

    def agent_runner(task_id, question, file_name, run_id):
        calls.append(task_id)
        return _ok_result(task_id)

    runner = EvaluationRunner(settings, client, agent_runner=agent_runner)  # type: ignore[arg-type]
    events = list(runner.iter_run())
    assert events[-1]["event"] == "run_finished"
    assert events[-1]["completed"] == 20
    assert events[-1]["failed"] == 0
    assert len(calls) == 20
    store = RunStore(settings.run_dir)
    run, records = load_run_snapshot(store, events[-1]["run_id"])
    assert len(records) == 20
    assert all(record["status"] == "completed" for record in records)
    assert all(record["answer"] == f"answer-{record['task_id']}" for record in records)
    assert client.submit_calls == 0


def test_resume_after_interruption_skips_completed_and_resets_running(make_settings) -> None:
    settings = make_settings()
    client = FakeClient()
    calls: list[str] = []

    def interrupting(task_id, question, file_name, run_id):
        calls.append(task_id)
        if len(calls) == 9:
            raise KeyboardInterrupt("simulated interruption")
        return _ok_result(task_id)

    runner = EvaluationRunner(settings, client, agent_runner=interrupting)  # type: ignore[arg-type]
    with pytest.raises(KeyboardInterrupt):
        list(runner.iter_run())
    store = RunStore(settings.run_dir)
    run_id = store.latest_run_id()
    assert run_id is not None
    _, records = load_run_snapshot(store, run_id)
    completed = [record for record in records if record["status"] == "completed"]
    running = [record for record in records if record["status"] == "running"]
    assert len(completed) == 8
    assert len(running) == 1
    assert len(calls) == 9

    resumed_calls: list[str] = []

    def resumed(task_id, question, file_name, run_id):
        resumed_calls.append(task_id)
        return _ok_result(task_id)

    runner2 = EvaluationRunner(settings, client, agent_runner=resumed)  # type: ignore[arg-type]
    events = list(runner2.iter_run(run_id=run_id))
    skipped = [event for event in events if event["event"] == "task_skipped"]
    finished = [event for event in events if event["event"] == "task_finished"]
    assert len(skipped) == 8
    assert len(finished) == 12
    assert len(resumed_calls) == 12
    assert "task-09" in resumed_calls  # the interrupted running task is retried
    assert not set(resumed_calls) & {f"task-{index:02d}" for index in range(1, 9)}
    assert events[-1]["completed"] == 20


def test_force_rerun_keeps_previous_attempts(make_settings) -> None:
    settings = make_settings()
    client = FakeClient()
    runner = EvaluationRunner(settings, client, agent_runner=lambda **kw: _ok_result(kw["task_id"]))  # type: ignore[arg-type]
    events = list(runner.iter_run())
    run_id = events[-1]["run_id"]
    store = RunStore(settings.run_dir)

    rerun_calls: list[str] = []

    def rerun(task_id, question, file_name, run_id):
        rerun_calls.append(task_id)
        return _ok_result(task_id, answer="new-answer")

    runner2 = EvaluationRunner(settings, client, agent_runner=rerun)  # type: ignore[arg-type]
    events2 = list(runner2.iter_run(run_id=run_id, force_task_ids={"task-05"}))
    assert rerun_calls == ["task-05"]
    record = store.load_task(run_id, "task-05")
    assert record is not None
    assert record["answer"] == "new-answer"
    assert record["attempt"] == 2
    assert len(record["attempts"]) == 1
    assert record["attempts"][0]["answer"] == "answer-task-05"
    assert events2[-1]["run_id"] == run_id


def test_one_task_failure_does_not_abort_others(make_settings) -> None:
    settings = make_settings()
    client = FakeClient()

    def sometimes_fail(task_id, question, file_name, run_id):
        if task_id == "task-03":
            raise RuntimeError("boom")
        return _ok_result(task_id)

    runner = EvaluationRunner(settings, client, agent_runner=sometimes_fail)  # type: ignore[arg-type]
    events = list(runner.iter_run())
    assert events[-1]["failed"] == 1
    assert events[-1]["completed"] == 19
    store = RunStore(settings.run_dir)
    record = store.load_task(events[-1]["run_id"], "task-03")
    assert record is not None
    assert record["status"] == "failed"
    assert record["answer"] == ""
    assert "RuntimeError" in record["error"]


def test_api_count_other_than_20_warns_without_fabricating(make_settings) -> None:
    settings = make_settings()
    client = FakeClient(_questions(3))
    runner = EvaluationRunner(settings, client, agent_runner=lambda **kw: _ok_result(kw["task_id"]))  # type: ignore[arg-type]
    events = list(runner.iter_run())
    assert events[-1]["total"] == 3
    assert any("3 preguntas" in warning for warning in events[-1]["warnings"])


def test_export_json_csv_xlsx_and_no_submit(make_settings) -> None:
    settings = make_settings(ATLAS_API_KEY="oc_sk_supersecretvalue")
    client = FakeClient()
    runner = EvaluationRunner(settings, client, agent_runner=lambda **kw: _ok_result(kw["task_id"]))  # type: ignore[arg-type]
    run_id = list(runner.iter_run())[-1]["run_id"]
    store = RunStore(settings.run_dir)
    json_path = export_results(store, run_id, "json")
    csv_path = export_results(store, run_id, "csv")
    xlsx_path = export_results(store, run_id, "xlsx")
    assert json_path.exists() and csv_path.exists() and xlsx_path.exists()
    assert "oc_sk_supersecretvalue" not in json_path.read_text(encoding="utf-8")
    assert len(csv_path.read_text(encoding="utf-8").strip().splitlines()) == 21
    import pandas as pd

    frame = pd.read_excel(xlsx_path)
    assert len(frame) == 20
    assert list(frame.columns) == [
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
    ]
    assert client.submit_calls == 0
    with pytest.raises(ValueError):
        export_results(store, run_id, "xml")


def test_build_submission_requires_identity_and_space(make_settings) -> None:
    settings = make_settings()
    client = FakeClient()
    runner = EvaluationRunner(settings, client, agent_runner=lambda **kw: _ok_result(kw["task_id"]))  # type: ignore[arg-type]
    run_id = list(runner.iter_run())[-1]["run_id"]
    store = RunStore(settings.run_dir)
    submission = build_submission_from_store(store, run_id, username="alice", space_id="alice/ATLAS-Space")
    assert submission.username == "alice"
    assert submission.agent_code == "https://huggingface.co/spaces/alice/ATLAS-Space/tree/main"
    assert len(submission.answers) == 20
    assert all(isinstance(item, AnswerItem) for item in submission.answers)
    assert all(isinstance(item.submitted_answer, str) for item in submission.answers)
    with pytest.raises(ValueError):
        build_submission_from_store(store, run_id, username=None, space_id="alice/ATLAS-Space")
    with pytest.raises(ValueError):
        build_submission_from_store(store, run_id, username="alice", space_id=None)


def test_build_submission_respects_incomplete_flag(make_settings) -> None:
    settings = make_settings()
    store = RunStore(settings.run_dir)
    questions = _questions(2)
    run = store.create_run(questions, {"model_id": "x"})
    run_id = run["run_id"]
    record = store.load_task(run_id, "task-01")
    assert record is not None
    record["status"] = "completed"
    record["answer"] = "done"
    store.save_task(run_id, record)
    with pytest.raises(ValueError):
        build_submission_from_store(store, run_id, username="alice", space_id="alice/space")
    payload = build_submission_from_store(
        store, run_id, username="alice", space_id="alice/space", allow_incomplete=True
    )
    assert [item.submitted_answer for item in payload.answers] == ["done", ""]
    assert clean_candidate(" x ")[0] == "x"
