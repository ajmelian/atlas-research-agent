from __future__ import annotations

import pytest

from atlas.config import load_settings
from atlas.files import FileManager, TaskContext, copy_inbox_file, inbox_file_for, read_text_limited
from atlas.security.path_guard import PathSecurityError


def test_file_manager_creates_confined_workspaces(tmp_path) -> None:
    manager = FileManager(tmp_path / "runs")
    context = manager.new_context("run-1", "../task/../../x", "Question?", "data.csv")
    assert context.workspace.is_dir()
    assert context.workspace.is_relative_to((tmp_path / "runs").resolve())
    assert context.task_id == "../task/../../x"  # metadata is untouched; only paths are sanitised
    assert FileManager.resolve(context, "file.txt") == (context.workspace / "file.txt").resolve()
    with pytest.raises(PathSecurityError):
        FileManager.resolve(context, "../escape.txt")


def test_list_workspace_reports_relative_files(tmp_path) -> None:
    manager = FileManager(tmp_path / "runs")
    context = manager.new_context("run-1", "task-1", "Question?")
    (context.workspace / "a.txt").write_text("hello")
    (context.workspace / "sub").mkdir()
    (context.workspace / "sub" / "b.txt").write_text("world!")
    listed = FileManager.list_workspace(context)
    assert listed == [
        {"name": "a.txt", "size": 5},
        {"name": "sub/b.txt", "size": 6},
    ]


def test_read_text_limited_truncates_and_replaces_invalid_utf8(tmp_path) -> None:
    file_path = tmp_path / "sample.txt"
    file_path.write_bytes(b"hello \xff world")
    text, truncated = read_text_limited(file_path, 100)
    assert "hello" in text and "world" in text
    assert truncated is False
    text2, truncated2 = read_text_limited(file_path, 5)
    assert text2 == "hello" and truncated2 is True


def test_inbox_lookup_and_copy_require_exact_layout(tmp_path) -> None:
    inbox = tmp_path / "inbox"
    (inbox / "task-1").mkdir(parents=True)
    (inbox / "task-1" / "data.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    settings = load_settings({"ATLAS_API_KEY": "k", "ATLAS_LOCAL_TASK_FILES_DIR": str(inbox)})
    context = TaskContext(task_id="task-1", question="Q?", file_name="data.csv", workspace=tmp_path / "ws")
    context.ensure_workspace()
    found = inbox_file_for(settings, context)
    assert found == (inbox / "task-1" / "data.csv").resolve()
    copied = copy_inbox_file(settings, context)
    assert copied == (context.workspace / "data.csv").resolve()
    assert copied.read_text(encoding="utf-8").startswith("a,b")

    missing_settings = load_settings({"ATLAS_API_KEY": "k"})
    assert inbox_file_for(missing_settings, context) is None
    no_file_context = TaskContext(task_id="task-1", question="Q?", file_name="", workspace=tmp_path / "ws2")
    assert inbox_file_for(settings, no_file_context) is None
