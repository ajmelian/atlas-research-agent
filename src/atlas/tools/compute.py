"""Controlled Python calculation tool."""

from __future__ import annotations

from smolagents import Tool

from ..config import Settings
from ..security.executor import build_calculator_executor
from .common import clip, tool_error, tool_ok


class PythonCalculatorTool(Tool):
    name = "python_calculator"
    description = (
        "Run a short, controlled Python snippet for numeric, statistical, unit-conversion or data calculations. "
        "Only math, statistics, json and datetime are importable; there is no network, filesystem, OS or secret "
        "access. Assign the value you want back to a variable or leave it as the last expression; use print() for "
        "extra output. Execution time, output size and operations are limited. Returns JSON with output and logs."
    )
    inputs = {
        "code": {
            "type": "string",
            "description": "Python code to execute (no os/sys/subprocess/socket/open/network/filesystem).",
        }
    }
    output_type = "string"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        super().__init__()

    def forward(self, code: str) -> str:
        if not isinstance(code, str) or not code.strip():
            return tool_error("Código vacío", error_type="invalid_input")
        if len(code) > 6000:
            return tool_error("El código supera el máximo de 6000 caracteres", error_type="limit_exceeded")
        try:
            executor = build_calculator_executor(self.settings)
            result = executor(code)
            output = getattr(result, "output", None)
            logs = getattr(result, "logs", "") or ""
            logs_clipped, _ = clip(str(logs), 4000)
            return tool_ok({"output": output, "logs": logs_clipped})
        except Exception as exc:
            return tool_error(exc, error_type="execution_error")
