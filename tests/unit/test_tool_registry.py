from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from atlas.files import TaskContext
from atlas.tools import REQUIRED_TOOL_NAMES, build_task_tools


def _tools(make_settings, tmp_path: Path, search_fn=None):
    settings = make_settings()
    workspace = tmp_path / "ws"
    workspace.mkdir(parents=True, exist_ok=True)
    context = TaskContext(task_id="task-1", question="Synthetic?", file_name="", workspace=workspace)
    client = SimpleNamespace()
    tools = build_task_tools(settings, context, client, search_fn=search_fn or (lambda q, n: []))  # type: ignore[arg-type]
    return tools, context


def test_registry_contains_required_tools_and_all_are_smolagents_callable(make_settings, tmp_path) -> None:
    tools, _ = _tools(make_settings, tmp_path)
    names = [tool.name for tool in tools]
    for required in REQUIRED_TOOL_NAMES:
        assert required in names
    for tool in tools:
        assert hasattr(tool, "is_initialized")
        assert callable(tool)
        assert tool.description
        assert tool.inputs


def test_tools_execute_through_smolagents_tool_call(make_settings, tmp_path) -> None:
    tools, _ = _tools(
        make_settings, tmp_path, search_fn=lambda q, n: [{"title": "T", "url": "https://example.org", "snippet": "S"}]
    )
    by_name = {tool.name: tool for tool in tools}
    search_output = by_name["web_search"](query="synthetic", max_results=1)
    assert "https://example.org" in search_output
    assert by_name["web_search"].is_initialized is True
    calc = json.loads(by_name["python_calculator"](code="2 + 2"))
    assert calc["ok"] is True and calc["output"] == 4
    scope = json.loads(by_name["download_task_file"](task_id="other"))
    assert scope["ok"] is False and scope["error_type"] == "scope_error"
    validation = json.loads(by_name["validate_answer"](question="Answer yes or no.", answer="yes"))
    assert validation["valid"] is True
