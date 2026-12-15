from __future__ import annotations

import json
from pathlib import Path

import pytest

from atlas.files import TaskContext
from atlas.tools.multimodal import VideoAnalyzerTool
from atlas.video import VideoError, validate_youtube_url


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/watch?v=abc123",
        "https://youtu.be/abc123",
        "https://m.youtube.com/watch?v=abc123",
    ],
)
def test_valid_youtube_urls(url: str) -> None:
    assert validate_youtube_url(url) == url


@pytest.mark.parametrize(
    "url",
    [
        "",
        "ftp://youtube.com/watch?v=x",
        "https://user:pass@youtube.com/watch?v=x",
        "https://example.com/video",
        "file:///etc/passwd",
    ],
)
def test_invalid_video_urls(url: str) -> None:
    with pytest.raises(VideoError):
        validate_youtube_url(url)


def test_video_tool_success_and_error(make_settings, tmp_path, monkeypatch) -> None:
    settings = make_settings()
    workspace = tmp_path / "ws"
    workspace.mkdir()
    context = TaskContext(task_id="t1", question="q", file_name="", workspace=workspace)
    tool = VideoAnalyzerTool(settings, context)

    def fake_analyze(settings, url, prompt, workspace):
        assert url == "https://www.youtube.com/watch?v=abc"
        assert "species" in prompt
        return {
            "url": url,
            "title": "Synthetic video",
            "duration_s": 12.0,
            "frames_analyzed": 12,
            "interval_s": 1.0,
            "vision_model": "test-vision",
            "analysis": '{"max_simultaneous_species": 2}',
        }

    monkeypatch.setattr("atlas.tools.multimodal.analyze_video", fake_analyze)
    result = json.loads(tool.forward("https://www.youtube.com/watch?v=abc", "Which bird species?"))
    assert result["ok"] is True
    assert result["frames_analyzed"] == 12

    def failing(settings, url, prompt, workspace):
        raise VideoError("download failed")

    monkeypatch.setattr("atlas.tools.multimodal.analyze_video", failing)
    error = json.loads(tool.forward("https://www.youtube.com/watch?v=abc", "prompt"))
    assert error["ok"] is False and error["error_type"] == "video_error"


def test_calculator_and_agent_allow_chess_import(make_settings) -> None:
    settings = make_settings()
    assert "chess" in settings.authorized_imports
    from atlas.tools.compute import PythonCalculatorTool

    result = json.loads(PythonCalculatorTool(settings).forward("import chess\nlen(list(chess.Board().legal_moves))"))
    assert result["ok"] is True and result["output"] == 20


def test_visit_webpage_sends_browser_like_headers(make_settings) -> None:
    import httpx

    from atlas.tools.web import VisitWebpageTool

    settings = make_settings()
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["ua"] = request.headers.get("user-agent", "")
        seen["accept"] = request.headers.get("accept", "")
        return httpx.Response(200, text="<html><body>ok</body></html>", headers={"content-type": "text/html"})

    tool = VisitWebpageTool(
        settings,
        transport=httpx.MockTransport(handler),
        resolver=lambda host, port: ["93.184.216.34"],
    )
    output = tool.forward("https://example.org/page")
    assert "ok" in output
    assert "Mozilla/5.0" in seen["ua"]
    assert "text/html" in seen["accept"]
    assert Path  # keep import used by annotations above
