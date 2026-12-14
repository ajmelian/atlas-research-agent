from __future__ import annotations

from types import SimpleNamespace

import app as app_module

from atlas.agent import TaskResult
from atlas.config import load_settings
from atlas.evaluation import RunStore
from atlas.gaia.schemas import Question, ScoreResponse


def _settings(tmp_path, **extra):
    env = {"ATLAS_API_KEY": "oc_sk_testkey", "ATLAS_RUN_DIR": str(tmp_path / "runs")}
    env.update(extra)
    return load_settings(env)


def _record(task_id: str, status: str = "completed", answer: str = "42") -> dict:
    return {
        "task_id": task_id,
        "question": "Synthetic?",
        "level": "1",
        "file_name": "",
        "status": status,
        "answer": answer,
        "raw_answer": answer,
        "error": "" if status == "completed" else "failed hard",
        "errors": [] if status == "completed" else ["failed hard"],
        "tools_used": ["web_search"],
        "steps": 2,
        "duration_s": 1.25,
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
        "attempt": 1,
    }


def _seed_run(tmp_path, records: list[dict]) -> tuple:
    settings = _settings(tmp_path)
    store = RunStore(settings.run_dir)
    questions = [{"task_id": r["task_id"], "question": "Synthetic?", "Level": "1", "file_name": ""} for r in records]
    run = store.create_run(questions, {"model_id": "synthetic"})
    for record in records:
        store.save_task(run["run_id"], record)
    store.save_run(run)
    return settings, store, run["run_id"]


def test_profile_username_and_table_formatting() -> None:
    assert app_module.profile_username(None) is None
    assert app_module.profile_username(SimpleNamespace(username="alice")) == "alice"
    assert app_module.profile_username({"username": "bob"}) == "bob"
    rows = app_module.table_rows([_record("t1")])
    assert rows[0][0] == "t1"
    assert rows[0][7] == "no disponible"
    assert rows[0][8] == "no disponible"
    assert rows[0][4] == "1.2"


def test_run_single_requires_model_credentials(tmp_path) -> None:
    settings = load_settings({"ATLAS_RUN_DIR": str(tmp_path / "runs")})
    outcome = app_module.run_single(settings, question="Synthetic?")
    assert outcome["ok"] is False
    assert "Configuración incompleta" in outcome["detail"]


def test_run_single_custom_question_with_double(tmp_path, monkeypatch) -> None:
    settings = _settings(tmp_path)

    class FakeClient:
        def __init__(self, *a, **k):
            pass

        def close(self):
            pass

    class FakeAgent:
        def __init__(self, *a, **k):
            pass

        def run(self, task_id, question, file_name="", run_id="single", trace_path=None):
            return TaskResult(
                task_id=task_id, status="completed", answer="42", tools_used=["python_calculator"], duration_s=0.2
            )

    monkeypatch.setattr(app_module, "GaiaClient", FakeClient)
    monkeypatch.setattr(app_module, "AtlasAgent", FakeAgent)
    outcome = app_module.run_single(settings, question="What is 6*7?")
    assert outcome["ok"] is True
    assert outcome["answer"] == "42"
    assert "python_calculator" in outcome["detail"]
    assert "no disponible" in outcome["detail"]


def test_evaluation_progress_yields_table_and_never_submits(tmp_path, monkeypatch) -> None:
    settings = _settings(tmp_path)

    class FakeGaiaClient:
        submit_calls = 0

        def __init__(self, *a, **k):
            pass

        def get_questions(self):
            return [Question(f"synthetic-{i}", f"Question {i}?", "1", "") for i in range(2)]

        def submit(self, payload):
            FakeGaiaClient.submit_calls += 1
            raise AssertionError("must not submit")

        def close(self):
            pass

    class FakeAtlasAgent:
        def __init__(self, *a, **k):
            pass

        def run(self, task_id, question, file_name="", run_id="single", trace_path=None):
            return TaskResult(
                task_id=task_id,
                status="completed",
                answer=f"ans-{task_id}",
                tools_used=["web_search"],
                steps=1,
                duration_s=0.1,
                tokens_input=10,
                tokens_output=5,
                cost_usd=0.0001,
            )

    monkeypatch.setattr(app_module, "GaiaClient", FakeGaiaClient)
    monkeypatch.setattr("atlas.evaluation.runner.AtlasAgent", FakeAtlasAgent)
    events = list(app_module.evaluation_progress(settings, None, force=False))
    assert len(events) >= 3
    final_message, final_rows, run_id = events[-1]
    assert "Evaluación terminada" in final_message
    assert run_id is not None
    assert len(final_rows) == 2
    assert final_rows[0][2] == "ans-synthetic-0"
    assert FakeGaiaClient.submit_calls == 0


def test_export_and_separate_submit_flow(tmp_path, monkeypatch) -> None:
    records = [_record("task-01", "completed", "42"), _record("task-02", "failed", "")]
    settings, store, run_id = _seed_run(tmp_path, records)

    message, path = app_module.run_export(settings, "json", run_id)
    assert "Exportado" in message and path and str(path).endswith(".json")

    assert "iniciar sesión" in app_module.submit_official(settings, None, run_id, False)

    monkeypatch.delenv("SPACE_ID", raising=False)
    monkeypatch.setenv("SPACE_ID", "alice/ATLAS-Space")
    captured: dict = {}

    class FakeGaiaClient:
        def __init__(self, *a, **k):
            pass

        def submit(self, payload):
            captured["payload"] = payload
            return ScoreResponse("alice", 65.0, 13, 20, "ok", "2026-12-14T00:00:00Z")

        def close(self):
            pass

    monkeypatch.setattr(app_module, "GaiaClient", FakeGaiaClient)
    before = store.load_task(run_id, "task-01")
    result = app_module.submit_official(settings, SimpleNamespace(username="alice"), run_id, allow_incomplete=True)
    assert "65.0 %" in result and "13/20" in result
    assert captured["payload"].username == "alice"
    assert captured["payload"].agent_code == "https://huggingface.co/spaces/alice/ATLAS-Space/tree/main"
    assert [item.submitted_answer for item in captured["payload"].answers] == ["42", ""]
    after = store.load_task(run_id, "task-01")
    assert after == before  # submission never mutates stored results

    monkeypatch.delenv("SPACE_ID", raising=False)
    blocked = app_module.submit_official(settings, SimpleNamespace(username="alice"), run_id, True)
    assert "Envío no realizado" in blocked


def test_submit_without_run_and_export_without_run(tmp_path) -> None:
    settings = _settings(tmp_path)
    assert "No hay" in app_module.run_export(settings, "json", None)[0]
    assert "No hay" in app_module.submit_official(settings, SimpleNamespace(username="alice"), None, True)
