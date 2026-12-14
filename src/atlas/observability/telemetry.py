"""Optional OpenTelemetry integration (disabled by default)."""

from __future__ import annotations

from typing import Any

from ..config import Settings


def init_telemetry(settings: Settings) -> Any | None:
    """Initialise OpenTelemetry only when enabled and installed.

    Returns the tracer (or ``None``) and never raises because telemetry is optional.
    """

    if not settings.otel_enabled:
        return None
    try:
        from opentelemetry import trace

        return trace.get_tracer("atlas-research-agent")
    except Exception:
        return None


def start_span(tracer: Any | None, name: str, **attributes: Any) -> Any:
    """Start a span when a tracer is available, otherwise return a no-op context."""

    import contextlib

    if tracer is None:
        return contextlib.nullcontext()
    try:
        return tracer.start_as_current_span(name, attributes=attributes)
    except Exception:
        return contextlib.nullcontext()
