from __future__ import annotations

import json

import pytest

from atlas.evaluation import RunStore, new_run_id, utc_now


def _question(index: int) -> dict:
    return {"task_id": f"task-{index:02d}", "question": f"Question {index}?", "Level": "1", "file_name": ""}


def test_create_load_list_and_latest(tmp_path) -> None:
    store = RunStore(tmp_path / "runs")
    assert store.latest_run_id() is None
    run1 = store.create_run([_question(1), _question(2)], {"model_id": "x"}, run_id="run-one")
    run2 = store.create_run([_question(3)], {"model_id": "y"}, run_id="run-two")
    assert store.load_run("run-one")["run_id"] == "run-one"
    assert store.load_run("run-two")["run_id"] == "run-two"
    assert store.latest_run_id() in {"run-one", "run-two"}
    assert {item["run_id"] for item in store.list_runs()} == {"run-one", "run-two"}
    tasks = store.load_tasks("run-one", run1)
    assert set(tasks) == {"task-01", "task-02"}
    assert all(record["status"] == "pending" for record in tasks.values())
    assert run2["order"] == ["task-03"]
    with pytest.raises(FileExistsError):
        store.create_run([_question(1)], {}, run_id="run-one")
    with pytest.raises(FileNotFoundError):
        store.load_run("missing")


def test_run_id_path_traversal_rejected(tmp_path) -> None:
    store = RunStore(tmp_path / "runs")
    with pytest.raises(ValueError):
        store.run_dir("../escape")
    with pytest.raises(ValueError):
        store.run_dir("a/b")


def test_save_task_is_atomic_and_leave_no_tmp_files(tmp_path) -> None:
    store = RunStore(tmp_path / "runs")
    run = store.create_run([_question(1)], {})
    run_id = run["run_id"]
    record = store.load_task(run_id, "task-01")
    assert record is not None
    record["status"] = "completed"
    record["answer"] = "42"
    store.save_task(run_id, record)
    loaded = store.load_task(run_id, "task-01")
    assert loaded is not None and loaded["answer"] == "42"
    assert not list((store.run_dir(run_id) / "tasks").glob("*.tmp"))
    raw = json.loads((store.run_dir(run_id) / "tasks" / "task-01.json").read_text(encoding="utf-8"))
    assert raw["status"] == "completed"


def test_reset_running_and_snapshot_attempt(tmp_path) -> None:
    store = RunStore(tmp_path / "runs")
    run = store.create_run([_question(1), _question(2)], {})
    run_id = run["run_id"]
    record = store.load_task(run_id, "task-01")
    assert record is not None
    record.update({"status": "running", "attempt": 1, "answer": "", "tools_used": ["web_search"]})
    store.save_task(run_id, record)
    second = store.load_task(run_id, "task-02")
    assert second is not None
    second.update({"status": "completed", "answer": "ok", "attempt": 1})
    store.save_task(run_id, second)
    snapshot = store.snapshot_attempt(second)
    assert snapshot["answer"] == "ok" and snapshot["attempt"] == 1
    reset_count = store.reset_running(run_id)
    assert reset_count == 1
    first_after = store.load_task(run_id, "task-01")
    assert first_after is not None and first_after["status"] == "pending"
    assert "interrumpida" in first_after["error"]
    second_after = store.load_task(run_id, "task-02")
    assert second_after is not None and second_after["status"] == "completed"


def test_new_run_id_and_utc_now_format() -> None:
    run_id = new_run_id()
    assert "T" in run_id and run_id.endswith(run_id.split("-")[-1])
    assert utc_now().endswith("+00:00")
