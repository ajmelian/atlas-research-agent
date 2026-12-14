from __future__ import annotations

import json
import zipfile
from pathlib import Path

import fitz
import pandas as pd
import pytest

from atlas.files import TaskContext
from atlas.gaia.client import DownloadedFile
from atlas.gaia.errors import GaiaNotFoundError
from atlas.tools.files import (
    ArchiveReaderTool,
    DownloadTaskFileTool,
    PdfReaderTool,
    ReadTextFileTool,
    SpreadsheetReaderTool,
)


def _ctx(tmp_path: Path, file_name: str = "") -> TaskContext:
    workspace = tmp_path / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    return TaskContext(task_id="task-1", question="Synthetic?", file_name=file_name, workspace=workspace)


class FakeDownloadClient:
    def __init__(self, mode: str = "ok"):
        self.mode = mode
        self.calls: list[str] = []

    def download_file_to(self, task_id: str, dest_path: Path, max_bytes: int) -> DownloadedFile:
        self.calls.append(task_id)
        if self.mode == "missing":
            raise GaiaNotFoundError("No file path associated with task_id task-1.")
        dest_path.write_bytes(b"col1,col2\n1,2\n")
        return DownloadedFile(path=dest_path, size=dest_path.stat().st_size, content_type="text/csv", task_id=task_id)


def test_download_tool_scope_and_success(make_settings, tmp_path) -> None:
    settings = make_settings()
    ctx = _ctx(tmp_path, "data.csv")
    client = FakeDownloadClient()
    tool = DownloadTaskFileTool(settings, client, ctx)  # type: ignore[arg-type]
    ok = json.loads(tool.forward("task-1"))
    assert ok["ok"] is True
    assert ok["path"] == "data.csv"
    assert ok["source"] == "gaia_api"
    assert (ctx.workspace / "data.csv").exists()
    assert client.calls == ["task-1"]

    scope = json.loads(tool.forward("other-task"))
    assert scope["ok"] is False and scope["error_type"] == "scope_error"
    assert client.calls == ["task-1"]

    no_file_ctx = _ctx(tmp_path / "other")
    no_file = DownloadTaskFileTool(settings, client, no_file_ctx)  # type: ignore[arg-type]
    result = json.loads(no_file.forward("task-1"))
    assert result["ok"] is False and result["error_type"] == "no_file"


def test_download_404_returns_structured_error_and_optional_inbox(tmp_path) -> None:
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    (inbox / "task-1__data.csv").write_text("a,b\n3,4\n", encoding="utf-8")
    ctx = _ctx(tmp_path / "ws", "data.csv")
    client = FakeDownloadClient("missing")

    settings_no_inbox = __import__("atlas.config", fromlist=["load_settings"]).load_settings(
        {"ATLAS_API_KEY": "k", "ATLAS_RUN_DIR": str(tmp_path / "runs")}
    )
    result = json.loads(DownloadTaskFileTool(settings_no_inbox, client, ctx).forward("task-1"))  # type: ignore[arg-type]
    assert result["ok"] is False and result["error_type"] == "file_not_found"

    settings_inbox = __import__("atlas.config", fromlist=["load_settings"]).load_settings(
        {"ATLAS_API_KEY": "k", "ATLAS_RUN_DIR": str(tmp_path / "runs"), "ATLAS_LOCAL_TASK_FILES_DIR": str(inbox)}
    )
    ctx2 = _ctx(tmp_path / "ws2", "data.csv")
    fallback = json.loads(DownloadTaskFileTool(settings_inbox, client, ctx2).forward("task-1"))  # type: ignore[arg-type]
    assert fallback["ok"] is True
    assert fallback["source"] == "local_inbox"
    assert (ctx2.workspace / "data.csv").read_text(encoding="utf-8").startswith("a,b")


def test_pdf_reader_extracts_text_metadata_and_handles_errors(make_settings, tmp_path) -> None:
    settings = make_settings()
    ctx = _ctx(tmp_path)
    pdf_path = ctx.workspace / "doc.pdf"
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Hello PDF page one")
    page2 = document.new_page()
    page2.insert_text((72, 72), "Second page content")
    document.set_metadata({"title": "Synthetic PDF"})
    document.save(pdf_path)
    document.close()
    (ctx.workspace / "broken.pdf").write_bytes(b"not a pdf")

    tool = PdfReaderTool(settings, ctx)
    result = json.loads(tool.forward("doc.pdf", ""))
    assert result["ok"] is True
    assert result["total_pages"] == 2
    assert "Hello PDF page one" in result["text"] and "Second page content" in result["text"]
    assert result["metadata"].get("title") == "Synthetic PDF"

    only_second = json.loads(tool.forward("doc.pdf", "2"))
    assert only_second["pages_read"] == [2]
    assert "Second page content" in only_second["text"]
    assert "page one" not in only_second["text"]

    broken = json.loads(tool.forward("broken.pdf", ""))
    assert broken["ok"] is False and broken["error_type"] == "pdf_error"
    traversal = json.loads(tool.forward("../../etc/passwd", ""))
    assert traversal["ok"] is False and traversal["error_type"] == "path_security"
    missing = json.loads(tool.forward("missing.pdf", ""))
    assert missing["ok"] is False


@pytest.fixture
def spreadsheet_workspace(make_settings, tmp_path):
    settings = make_settings()
    ctx = _ctx(tmp_path)
    frame = pd.DataFrame(
        {
            "name": ["apple", "banana", "apricot", "cherry"],
            "group": ["fruit", "fruit", "fruit", "fruit"],
            "value": [10, 20, 30, 40],
        }
    )
    frame.to_excel(ctx.workspace / "data.xlsx", index=False)
    frame.to_csv(ctx.workspace / "data.csv", index=False)
    frame.to_csv(ctx.workspace / "data.tsv", sep="\t", index=False)
    return settings, ctx, SpreadsheetReaderTool(settings, ctx)


def test_spreadsheet_operations(spreadsheet_workspace) -> None:
    settings, ctx, tool = spreadsheet_workspace
    columns = json.loads(tool.forward("data.xlsx", "columns"))
    assert columns["ok"] and {item["name"] for item in columns["result"]} == {"name", "group", "value"}

    preview = json.loads(tool.forward("data.csv", "preview", limit=2))
    assert preview["ok"] and len(preview["result"]) == 2 and preview["truncated"] is True

    filtered = json.loads(tool.forward("data.xlsx", "filter", column="name", operator="contains", value="ap"))
    assert filtered["ok"] and [row["name"] for row in filtered["result"]] == ["apple", "apricot"]

    numeric_filter = json.loads(tool.forward("data.xlsx", "filter", column="value", operator=">=", value="30"))
    assert [row["value"] for row in numeric_filter["result"]] == [30, 40]

    sorted_rows = json.loads(tool.forward("data.tsv", "sort", column="value", ascending="false"))
    assert sorted_rows["ok"] and [row["value"] for row in sorted_rows["result"]] == [40, 30, 20, 10]

    total = json.loads(tool.forward("data.csv", "aggregate", column="value", agg="sum"))
    assert total["result"]["sum_value"] == 100

    grouped = json.loads(tool.forward("data.xlsx", "aggregate", column="value", agg="mean", by="group"))
    assert grouped["result"][0]["mean_value"] == 25

    unsupported = json.loads(tool.forward("notes.txt", "preview"))
    assert unsupported["ok"] is False
    (ctx.workspace / "notes.txt").write_text("hello")
    unsupported = json.loads(tool.forward("notes.txt", "preview"))
    assert unsupported["ok"] is False and unsupported["error_type"] == "spreadsheet_error"

    bad_agg = json.loads(tool.forward("data.csv", "aggregate", column="value", agg="median"))
    assert bad_agg["ok"] is False


def test_archive_reader_lists_extracts_and_blocks_zip_slip(make_settings, tmp_path) -> None:
    settings = make_settings()
    ctx = _ctx(tmp_path)
    with zipfile.ZipFile(ctx.workspace / "ok.zip", "w") as zf:
        zf.writestr("hello.txt", "hello archive")
        zf.writestr("nested/data.txt", "nested data")
    tool = ArchiveReaderTool(settings, ctx)
    listed = json.loads(tool.forward("ok.zip", "list"))
    assert listed["ok"] and {item["name"] for item in listed["entries"]} == {"hello.txt", "nested/data.txt"}
    extracted = json.loads(tool.forward("ok.zip", "extract"))
    assert extracted["ok"] and "extracted/hello.txt" in extracted["extracted"]
    assert (ctx.workspace / "extracted" / "hello.txt").read_text() == "hello archive"

    with zipfile.ZipFile(ctx.workspace / "evil.zip", "w") as zf:
        zf.writestr("../evil.txt", "bad")
    blocked = json.loads(tool.forward("evil.zip", "extract"))
    assert blocked["ok"] is False and blocked["error_type"] == "archive_security"
    assert not (tmp_path / "evil.txt").exists()
    assert not (ctx.workspace / "evil.txt").exists()


def test_read_text_file_never_executes_python(make_settings, tmp_path) -> None:
    settings = make_settings()
    ctx = _ctx(tmp_path)
    script = ctx.workspace / "task_script.py"
    script.write_text(
        "from pathlib import Path\nPath('pwned.txt').write_text('executed')\nprint('hello')\n", encoding="utf-8"
    )
    tool = ReadTextFileTool(settings, ctx)
    result = json.loads(tool.forward("task_script.py"))
    assert result["ok"] is True
    assert "print('hello')" in result["text"]
    assert not (ctx.workspace / "pwned.txt").exists()
    traversal = json.loads(tool.forward("../outside.txt"))
    assert traversal["ok"] is False and traversal["error_type"] == "path_security"
