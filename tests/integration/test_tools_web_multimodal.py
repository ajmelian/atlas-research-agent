from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import httpx
from PIL import Image

from atlas.files import TaskContext
from atlas.tools.multimodal import AudioTranscriberTool, ImageAnalyzerTool
from atlas.tools.web import VisitWebpageTool, WebSearchTool, WikipediaSearchTool


def _ctx(tmp_path: Path) -> TaskContext:
    workspace = tmp_path / "ws"
    workspace.mkdir(exist_ok=True)
    return TaskContext(task_id="task-1", question="Synthetic?", file_name="", workspace=workspace)


def test_web_search_tool_results_empty_and_error(make_settings) -> None:
    settings = make_settings()
    tool = WebSearchTool(
        settings, search_fn=lambda query, n: [{"title": "T", "url": "https://example.org", "snippet": "S"}]
    )
    output = tool.forward("synthetic query", 3)
    payload = json.loads(output)
    assert payload["ok"] is True and payload["untrusted"] is True and payload["source"] == "web_search"
    assert payload["results"][0]["url"] == "https://example.org"

    empty_tool = WebSearchTool(settings, search_fn=lambda q, n: [])
    assert json.loads(empty_tool.forward("nothing", 3))["results"] == []

    def broken(query, n):
        raise TimeoutError("provider timeout")

    error_tool = WebSearchTool(settings, search_fn=broken)
    error = json.loads(error_tool.forward("query", 3))
    assert error["ok"] is False and error["error_type"] == "search_error"

    unsupported = WebSearchTool(make_settings(ATLAS_SEARCH_PROVIDER="other"))
    assert json.loads(unsupported.forward("q", 3))["ok"] is False


def test_visit_webpage_extracts_text_delimiters_and_blocks_ssrf(make_settings) -> None:
    settings = make_settings()
    html = (
        "<html><head><title>Test Page</title><script>alert('x')</script><style>.x{}</style></head>"
        "<body><nav>menu</nav><h1>Heading</h1><p>Useful   content here.</p></body></html>"
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "private.example":
            return httpx.Response(200, text="secret")
        return httpx.Response(200, text=html, headers={"content-type": "text/html; charset=utf-8"})

    def resolver(host: str, port: int) -> list[str]:
        return ["93.184.216.34"] if host != "private.example" else ["10.0.0.7"]

    tool = VisitWebpageTool(settings, transport=httpx.MockTransport(handler), resolver=resolver)
    output = json.loads(tool.forward("https://example.org/page"))
    assert output["ok"] is True and output["untrusted"] is True and output["source"] == "visit_webpage"
    assert "Test Page" in output["text"] and "Useful content here." in output["text"]
    assert "alert('x')" not in output["text"] and ".x{}" not in output["text"]

    blocked = json.loads(tool.forward("https://private.example/secret"))
    assert blocked["ok"] is False and blocked["error_type"] == "url_policy"

    local = json.loads(tool.forward("http://127.0.0.1/"))
    assert local["ok"] is False and local["error_type"] == "url_policy"

    binary_tool = VisitWebpageTool(
        settings,
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, content=b"binary-image", headers={"content-type": "image/png"})
        ),
        resolver=lambda host, port: ["93.184.216.34"],
    )
    binary = json.loads(binary_tool.forward("https://example.org/image.png"))
    assert binary["ok"] is False and binary["error_type"] == "fetch_error"

    broken_pdf = VisitWebpageTool(
        settings,
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, content=b"%PDF-broken", headers={"content-type": "application/pdf"})
        ),
        resolver=lambda host, port: ["93.184.216.34"],
    )
    broken = json.loads(broken_pdf.forward("https://example.org/broken.pdf"))
    assert broken["ok"] is False and broken["error_type"] == "fetch_error"

    import fitz

    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Remote PDF useful content")
    pdf_bytes = document.tobytes()
    document.close()
    pdf_tool = VisitWebpageTool(
        settings,
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, content=pdf_bytes, headers={"content-type": "application/pdf"})
        ),
        resolver=lambda host, port: ["93.184.216.34"],
    )
    pdf_output = json.loads(pdf_tool.forward("https://example.org/paper.pdf"))
    assert pdf_output["ok"] is True and pdf_output["untrusted"] is True
    assert "Remote PDF useful content" in pdf_output["text"]
    assert pdf_output["content_type"] == "application/pdf"


def test_wikipedia_tool(make_settings) -> None:
    settings = make_settings()

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params.get("list") == "search":
            return httpx.Response(200, json={"query": {"search": [{"title": "Synthetic Article"}]}})
        return httpx.Response(
            200,
            json={
                "query": {
                    "pages": {
                        "1": {
                            "title": "Synthetic Article",
                            "extract": "A short encyclopedic summary.",
                            "fullurl": "https://en.wikipedia.org/wiki/Synthetic_Article",
                        }
                    }
                }
            },
        )

    tool = WikipediaSearchTool(settings, transport=httpx.MockTransport(handler))
    output = json.loads(tool.forward("synthetic", 2))
    assert output["ok"] is True and output["untrusted"] is True and output["source"] == "wikipedia"
    assert "Synthetic Article" in output["text"] and "https://en.wikipedia.org/wiki/Synthetic_Article" in output["text"]

    empty = WikipediaSearchTool(
        settings, transport=httpx.MockTransport(lambda req: httpx.Response(200, json={"query": {"search": []}}))
    )
    empty_out = json.loads(empty.forward("nothing", 2))
    assert empty_out["ok"] is True and "No results found" in empty_out["text"]


def test_image_analyzer_uses_configured_endpoint(make_settings, tmp_path) -> None:
    settings = make_settings(ATLAS_API_KEY="oc_sk_testkey")
    ctx = _ctx(tmp_path)
    image_path = ctx.workspace / "picture.png"
    Image.new("RGB", (32, 32), color="red").save(image_path)
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content)
        captured["auth"] = request.headers.get("authorization")
        return httpx.Response(200, json={"choices": [{"message": {"content": "A red square."}}]})

    tool = ImageAnalyzerTool(settings, ctx, transport=httpx.MockTransport(handler))
    result = json.loads(tool.forward("picture.png", "What color is it?"))
    assert result["ok"] is True and result["text"] == "A red square."
    assert captured["url"].endswith("/chat/completions")
    assert captured["body"]["model"] == "deepseek-v4.1-flash"
    assert "data:image/png;base64," in json.dumps(captured["body"])
    assert captured["auth"] == "Bearer oc_sk_testkey"

    (ctx.workspace / "fake.png").write_text("not an image")
    invalid = json.loads(tool.forward("fake.png", "describe"))
    assert invalid["ok"] is False and invalid["error_type"] == "invalid_image"
    traversal = json.loads(tool.forward("../x.png", "describe"))
    assert traversal["ok"] is False and traversal["error_type"] == "path_security"


def test_image_analyzer_without_credentials_returns_explicit_error(make_settings, tmp_path) -> None:
    settings = make_settings(ATLAS_API_KEY="")
    ctx = _ctx(tmp_path)
    Image.new("RGB", (8, 8), color="blue").save(ctx.workspace / "small.png")
    tool = ImageAnalyzerTool(settings, ctx)
    result = json.loads(tool.forward("small.png", "describe"))
    assert result["ok"] is False and result["error_type"] == "multimodal_error"


def test_audio_transcriber_local_backend(make_settings, tmp_path, monkeypatch) -> None:
    from atlas import multimodal

    class FakeSegment:
        def __init__(self, text: str) -> None:
            self.text = text

    class FakeModel:
        def transcribe(self, audio, language=None, beam_size=1):
            assert len(audio) == 16000
            assert language is None
            return iter([FakeSegment(" hello "), FakeSegment("world ")]), SimpleNamespace(language="en")

    monkeypatch.setattr(multimodal, "_load_whisper_model", lambda *args, **kwargs: FakeModel())
    monkeypatch.setattr(multimodal, "_decode_audio_ffmpeg", lambda path: [0.0] * 16000)
    settings = make_settings()
    assert settings.audio_backend == "local"
    ctx = _ctx(tmp_path)
    (ctx.workspace / "clip.mp3").write_bytes(b"ID3fake-audio-bytes")
    tool = AudioTranscriberTool(settings, ctx)
    result = json.loads(tool.forward("clip.mp3", ""))
    assert result["ok"] is True
    assert result["text"] == "hello world"
    assert result["backend"] == "local"
    assert result["model"] == "faster-whisper:base"


def test_audio_transcriber_api_backend(make_settings, tmp_path) -> None:
    settings = make_settings(ATLAS_AUDIO_BACKEND="openai_compatible", ATLAS_AUDIO_API_KEY="audio-key")
    ctx = _ctx(tmp_path)
    (ctx.workspace / "clip.mp3").write_bytes(b"ID3fake-audio-bytes")
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("authorization")
        captured["content_type"] = request.headers.get("content-type", "")
        return httpx.Response(200, json={"text": "hello from audio"})

    tool = AudioTranscriberTool(settings, ctx, transport=httpx.MockTransport(handler))
    result = json.loads(tool.forward("clip.mp3", ""))
    assert result["ok"] is True and result["text"] == "hello from audio"
    assert result["model"] == "openai/whisper-large-v3-turbo"
    assert captured["url"] == "https://router.huggingface.co/v1/audio/transcriptions"
    assert captured["auth"] == "Bearer audio-key"
    assert "multipart/form-data" in captured["content_type"]

    bad_ext = ctx.workspace / "clip.txt"
    bad_ext.write_text("no")
    error = json.loads(tool.forward("clip.txt", ""))
    assert error["ok"] is False and error["error_type"] == "unsupported_format"

    no_key = AudioTranscriberTool(make_settings(ATLAS_AUDIO_BACKEND="openai_compatible", ATLAS_AUDIO_API_KEY=""), ctx)
    missing = json.loads(no_key.forward("clip.mp3", ""))
    assert missing["ok"] is False and missing["error_type"] == "audio_error"

    disabled = AudioTranscriberTool(make_settings(ATLAS_AUDIO_BACKEND="disabled"), ctx)
    disabled_result = json.loads(disabled.forward("clip.mp3", ""))
    assert disabled_result["ok"] is False and disabled_result["error_type"] == "audio_error"
