"""Restricted executor helpers for agent-generated code."""

from __future__ import annotations

from typing import Any

from ..config import ConfigError, Settings

CALCULATOR_IMPORTS = ["math", "statistics", "json", "datetime", "chess"]
MAX_CALCULATOR_OPERATIONS_HINT = 1_000_000


class ExecutorConfigurationError(ConfigError):
    """Raised when the configured executor cannot be initialised."""


def build_calculator_executor(settings: Settings) -> Any:
    """Create a LocalPythonExecutor for the PythonCalculator tool."""

    from smolagents.local_python_executor import LocalPythonExecutor

    try:
        executor = LocalPythonExecutor(
            additional_authorized_imports=CALCULATOR_IMPORTS,
            max_print_outputs_length=min(settings.tool_output_chars, 20000),
            timeout_seconds=5,
        )
        # LocalPythonExecutor needs the base Python tools registered before __call__.
        executor.send_tools({})
        return executor
    except Exception as exc:  # pragma: no cover - depends on smolagents internals
        raise ExecutorConfigurationError(f"No se pudo inicializar el ejecutor restringido: {exc}") from exc


def code_agent_executor_kwargs(settings: Settings) -> dict[str, Any]:
    """Executor configuration passed to CodeAgent.

    Docker is opt-in. With Docker, we fail explicitly if the SDK is unavailable so
    the operator never believes isolation is active when it is not.
    """

    if settings.executor_type == "local":
        return {"executor_kwargs": {"timeout_seconds": settings.code_timeout_s}}
    if settings.executor_type == "docker":
        try:
            import docker  # noqa: F401
        except Exception as exc:
            raise ExecutorConfigurationError(
                "ATLAS_EXECUTOR_TYPE=docker requiere el extra 'docker' de smolagents y un daemon accesible"
            ) from exc
        # DockerExecutor accepts network/image kwargs; keep the container network disabled.
        return {"executor_kwargs": {"network": False, "timeout_seconds": settings.code_timeout_s}}
    raise ExecutorConfigurationError(f"Ejecutor no soportado: {settings.executor_type}")


def sanitized_executor_env() -> dict[str, str]:
    """Minimal environment for helper processes: never include secrets."""

    return {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "PYTHONIOENCODING": "utf-8"}
