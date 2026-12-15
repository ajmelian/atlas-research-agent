"""Per-task tool registry."""

from __future__ import annotations

from typing import Any

import httpx

from ..config import Settings
from ..files import TaskContext
from ..gaia.client import GaiaClient
from ..research.web import SearchFn
from ..validation import make_answer_validator_tool
from .chess import ChessAnalyzerTool
from .compute import PythonCalculatorTool
from .files import (
    ArchiveReaderTool,
    DownloadTaskFileTool,
    PdfReaderTool,
    ReadTextFileTool,
    SpreadsheetReaderTool,
)
from .multimodal import AudioTranscriberTool, ImageAnalyzerTool, VideoAnalyzerTool
from .web import VisitWebpageTool, WebSearchTool, WikipediaSearchTool

REQUIRED_TOOL_NAMES = (
    "web_search",
    "visit_webpage",
    "wikipedia_search",
    "download_task_file",
    "read_pdf",
    "read_spreadsheet",
    "python_calculator",
    "analyze_image",
    "transcribe_audio",
    "read_archive",
    "validate_answer",
)
AUXILIARY_TOOL_NAMES = ("read_text_file", "analyze_video", "chess_analyze")


def build_task_tools(
    settings: Settings,
    context: TaskContext,
    client: GaiaClient,
    *,
    search_fn: SearchFn | None = None,
    http_transport: httpx.BaseTransport | None = None,
    resolver: Any = None,
) -> list[Any]:
    """Instantiate all tools bound to the current task context."""

    return [
        WebSearchTool(settings, search_fn=search_fn, task_id=context.task_id),
        VisitWebpageTool(settings, transport=http_transport, resolver=resolver, task_id=context.task_id),
        WikipediaSearchTool(settings, transport=http_transport, task_id=context.task_id),
        DownloadTaskFileTool(settings, client, context),
        PdfReaderTool(settings, context),
        SpreadsheetReaderTool(settings, context),
        PythonCalculatorTool(settings),
        ChessAnalyzerTool(settings),
        ImageAnalyzerTool(settings, context, transport=http_transport),
        AudioTranscriberTool(settings, context, transport=http_transport),
        VideoAnalyzerTool(settings, context),
        ArchiveReaderTool(settings, context),
        ReadTextFileTool(settings, context),
        make_answer_validator_tool(),
    ]
