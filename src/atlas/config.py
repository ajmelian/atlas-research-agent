"""Typed configuration for ATLAS Research Agent.

All values come from environment variables (or Hugging Face Space secrets).
Secrets are never included in ``redacted_summary``.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

SUPPORTED_PROVIDERS = ("hf", "openai_compatible", "litellm")
DEFAULT_OPENCODE_BASE = "https://opencode.ai/inference/go/openai/v1"
DEFAULT_MODEL_ID = "deepseek-v4.1-flash"
DEFAULT_GAIA_API_URL = "https://agents-course-unit4-scoring.hf.space"
DEFAULT_AUDIO_BASE = "https://router.huggingface.co/v1"
DEFAULT_AUDIO_MODEL = "openai/whisper-large-v3-turbo"
DEFAULT_VISION_MODEL = "deepseek-v4.1-flash"
DEFAULT_AUTHORIZED_IMPORTS = (
    "math",
    "statistics",
    "re",
    "json",
    "datetime",
    "collections",
    "itertools",
    "unicodedata",
    "chess",
)


class ConfigError(ValueError):
    """Raised when configuration is missing or invalid."""


def _get(env: Mapping[str, str], key: str, default: str | None = None) -> str | None:
    value = env.get(key)
    if value is None or value.strip() == "":
        return default
    return value.strip()


def _int(
    env: Mapping[str, str], key: str, default: int, *, minimum: int | None = None, maximum: int | None = None
) -> int:
    raw = _get(env, key)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigError(f"{key} debe ser un entero válido") from exc
    if minimum is not None and value < minimum:
        raise ConfigError(f"{key} debe ser >= {minimum}")
    if maximum is not None and value > maximum:
        raise ConfigError(f"{key} debe ser <= {maximum}")
    return value


def _float(
    env: Mapping[str, str],
    key: str,
    default: float | None,
    *,
    minimum: float | None = None,
    maximum: float | None = None,
) -> float | None:
    raw = _get(env, key)
    if raw is None:
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigError(f"{key} debe ser un número válido") from exc
    if minimum is not None and value < minimum:
        raise ConfigError(f"{key} debe ser >= {minimum}")
    if maximum is not None and value > maximum:
        raise ConfigError(f"{key} debe ser <= {maximum}")
    return value


def _bool(env: Mapping[str, str], key: str, default: bool) -> bool:
    raw = _get(env, key)
    if raw is None:
        return default
    lowered = raw.lower()
    if lowered in {"1", "true", "yes", "on"}:
        return True
    if lowered in {"0", "false", "no", "off"}:
        return False
    raise ConfigError(f"{key} debe ser booleano (true/false)")


def _csv(env: Mapping[str, str], key: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = _get(env, key)
    if raw is None:
        return default
    return tuple(part.strip() for part in raw.split(",") if part.strip())


@dataclass(frozen=True)
class Settings:
    # Model
    model_provider: str = "openai_compatible"
    model_id: str = DEFAULT_MODEL_ID
    model_provider_name: str | None = None
    api_base: str | None = DEFAULT_OPENCODE_BASE
    api_key: str | None = None
    user_agent: str = "atlas-research-agent/0.1"
    temperature: float = 0.0
    max_tokens: int = 4096
    max_steps: int = 20
    agent_type: str = "code"
    max_question_time_s: int = 300
    requests_per_minute: float = 30.0
    executor_type: str = "local"
    code_timeout_s: int = 180
    stockfish_path: str | None = None
    authorized_imports: tuple[str, ...] = DEFAULT_AUTHORIZED_IMPORTS
    recovery_enabled: bool = True
    planning_interval: int | None = None
    # Vision
    vision_model: str | None = None
    vision_api_base: str | None = None
    vision_api_key: str | None = None
    # Audio
    audio_backend: str = "local"
    audio_api_base: str = DEFAULT_AUDIO_BASE
    audio_model: str = DEFAULT_AUDIO_MODEL
    audio_api_key: str | None = None
    audio_language: str | None = None
    audio_local_model: str = "base"
    audio_local_device: str = "cpu"
    audio_local_compute_type: str = "int8"
    # GAIA API
    gaia_api_url: str = DEFAULT_GAIA_API_URL
    gaia_timeout_s: float = 30.0
    gaia_max_retries: int = 2
    # Persistence and limits
    run_dir: Path = Path(".atlas/runs")
    max_download_mb: int = 20
    max_web_mb: int = 8
    max_web_chars: int = 20000
    max_pdf_pages: int = 50
    max_pdf_chars: int = 100000
    max_sheet_rows: int = 50000
    max_sheet_cols: int = 200
    max_zip_entries: int = 100
    max_zip_uncompressed_mb: int = 50
    max_zip_ratio: int = 100
    max_image_mb: int = 10
    max_image_dim: int = 4096
    max_audio_mb: int = 25
    search_provider: str = "ddgs"
    wikipedia_lang: str = "en"
    tool_output_chars: int = 20000
    local_task_files_dir: Path | None = None
    # Cost
    price_input_per_mtok: float | None = None
    price_output_per_mtok: float | None = None
    # Observability
    log_level: str = "INFO"
    otel_enabled: bool = False

    @property
    def max_download_bytes(self) -> int:
        return self.max_download_mb * 1024 * 1024

    @property
    def max_web_bytes(self) -> int:
        return self.max_web_mb * 1024 * 1024

    @property
    def max_zip_uncompressed_bytes(self) -> int:
        return self.max_zip_uncompressed_mb * 1024 * 1024


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build and validate settings from an environment mapping."""

    source: Mapping[str, str] = os.environ if env is None else env
    provider = (_get(source, "ATLAS_MODEL_PROVIDER", "openai_compatible") or "").lower()
    if provider not in SUPPORTED_PROVIDERS:
        raise ConfigError(
            f"ATLAS_MODEL_PROVIDER no soportado: {provider}. Valores válidos: {', '.join(SUPPORTED_PROVIDERS)}"
        )

    model_id = _get(source, "ATLAS_MODEL_ID", DEFAULT_MODEL_ID) or DEFAULT_MODEL_ID

    if provider == "openai_compatible":
        default_base = DEFAULT_OPENCODE_BASE
    elif provider == "hf":
        default_base = None
    else:
        default_base = None
    api_base = _get(source, "ATLAS_API_BASE", default_base)
    api_key = _get(source, "ATLAS_API_KEY")
    if api_key is None:
        if provider == "hf":
            api_key = _get(source, "HF_TOKEN")
        elif provider == "openai_compatible":
            api_key = _get(source, "OPENAI_API_KEY")

    agent_type = (_get(source, "ATLAS_AGENT_TYPE", "code") or "code").lower()
    if agent_type not in {"code", "tool_calling"}:
        raise ConfigError("ATLAS_AGENT_TYPE debe ser 'code' o 'tool_calling'")
    executor_type = (_get(source, "ATLAS_EXECUTOR_TYPE", "local") or "local").lower()
    if executor_type not in {"local", "docker"}:
        raise ConfigError("ATLAS_EXECUTOR_TYPE debe ser 'local' o 'docker'")

    planning_raw = _get(source, "ATLAS_PLANNING_INTERVAL")
    planning_interval: int | None = None
    if planning_raw is not None:
        try:
            planning_interval = int(planning_raw)
        except ValueError as exc:
            raise ConfigError("ATLAS_PLANNING_INTERVAL debe ser un entero válido") from exc
        if planning_interval < 1:
            raise ConfigError("ATLAS_PLANNING_INTERVAL debe ser >= 1")

    run_dir_raw = _get(source, "ATLAS_RUN_DIR", ".atlas/runs") or ".atlas/runs"
    local_files_raw = _get(source, "ATLAS_LOCAL_TASK_FILES_DIR")

    settings = Settings(
        model_provider=provider,
        model_id=model_id,
        model_provider_name=_get(source, "ATLAS_MODEL_PROVIDER_NAME"),
        api_base=api_base,
        api_key=api_key,
        user_agent=_get(source, "ATLAS_USER_AGENT", "atlas-research-agent/0.1") or "atlas-research-agent/0.1",
        temperature=_float(source, "ATLAS_TEMPERATURE", 0.0, minimum=0.0, maximum=2.0) or 0.0,
        max_tokens=_int(source, "ATLAS_MAX_TOKENS", 4096, minimum=1, maximum=384000),
        max_steps=_int(source, "ATLAS_MAX_STEPS", 20, minimum=1, maximum=50),
        agent_type=agent_type,
        max_question_time_s=_int(source, "ATLAS_MAX_QUESTION_TIME_S", 300, minimum=10, maximum=7200),
        requests_per_minute=_float(source, "ATLAS_REQUESTS_PER_MINUTE", 30.0, minimum=1.0, maximum=6000.0) or 30.0,
        executor_type=executor_type,
        code_timeout_s=_int(source, "ATLAS_CODE_TIMEOUT_S", 180, minimum=5, maximum=600),
        stockfish_path=_get(source, "ATLAS_STOCKFISH_PATH"),
        authorized_imports=_csv(source, "ATLAS_AUTHORIZED_IMPORTS", DEFAULT_AUTHORIZED_IMPORTS),
        recovery_enabled=_bool(source, "ATLAS_RECOVERY_ENABLED", True),
        planning_interval=planning_interval,
        vision_model=_get(source, "ATLAS_VISION_MODEL"),
        vision_api_base=_get(source, "ATLAS_VISION_API_BASE"),
        vision_api_key=_get(source, "ATLAS_VISION_API_KEY"),
        audio_backend=(_get(source, "ATLAS_AUDIO_BACKEND", "local") or "local").lower(),
        audio_api_base=_get(source, "ATLAS_AUDIO_API_BASE", DEFAULT_AUDIO_BASE) or DEFAULT_AUDIO_BASE,
        audio_model=_get(source, "ATLAS_AUDIO_MODEL", DEFAULT_AUDIO_MODEL) or DEFAULT_AUDIO_MODEL,
        audio_api_key=_get(source, "ATLAS_AUDIO_API_KEY") or _get(source, "HF_TOKEN"),
        audio_language=_get(source, "ATLAS_AUDIO_LANGUAGE"),
        audio_local_model=_get(source, "ATLAS_AUDIO_LOCAL_MODEL", "base") or "base",
        audio_local_device=_get(source, "ATLAS_AUDIO_LOCAL_DEVICE", "cpu") or "cpu",
        audio_local_compute_type=_get(source, "ATLAS_AUDIO_LOCAL_COMPUTE_TYPE", "int8") or "int8",
        gaia_api_url=_get(source, "ATLAS_GAIA_API_URL", DEFAULT_GAIA_API_URL) or DEFAULT_GAIA_API_URL,
        gaia_timeout_s=_float(source, "ATLAS_GAIA_TIMEOUT_S", 30.0, minimum=1.0, maximum=600.0) or 30.0,
        gaia_max_retries=_int(source, "ATLAS_GAIA_MAX_RETRIES", 2, minimum=0, maximum=10),
        run_dir=Path(run_dir_raw),
        max_download_mb=_int(source, "ATLAS_MAX_DOWNLOAD_MB", 20, minimum=1, maximum=500),
        max_web_mb=_int(source, "ATLAS_MAX_WEB_MB", 8, minimum=1, maximum=100),
        max_web_chars=_int(source, "ATLAS_MAX_WEB_CHARS", 20000, minimum=100, maximum=2_000_000),
        max_pdf_pages=_int(source, "ATLAS_MAX_PDF_PAGES", 50, minimum=1, maximum=2000),
        max_pdf_chars=_int(source, "ATLAS_MAX_PDF_CHARS", 100000, minimum=100, maximum=5_000_000),
        max_sheet_rows=_int(source, "ATLAS_MAX_SHEET_ROWS", 50000, minimum=1, maximum=2_000_000),
        max_sheet_cols=_int(source, "ATLAS_MAX_SHEET_COLS", 200, minimum=1, maximum=5000),
        max_zip_entries=_int(source, "ATLAS_MAX_ZIP_ENTRIES", 100, minimum=1, maximum=10000),
        max_zip_uncompressed_mb=_int(source, "ATLAS_MAX_ZIP_UNCOMPRESSED_MB", 50, minimum=1, maximum=2000),
        max_zip_ratio=_int(source, "ATLAS_MAX_ZIP_RATIO", 100, minimum=1, maximum=100000),
        max_image_mb=_int(source, "ATLAS_MAX_IMAGE_MB", 10, minimum=1, maximum=200),
        max_image_dim=_int(source, "ATLAS_MAX_IMAGE_DIM", 4096, minimum=64, maximum=32768),
        max_audio_mb=_int(source, "ATLAS_MAX_AUDIO_MB", 25, minimum=1, maximum=500),
        search_provider=(_get(source, "ATLAS_SEARCH_PROVIDER", "ddgs") or "ddgs").lower(),
        wikipedia_lang=(_get(source, "ATLAS_WIKIPEDIA_LANG", "en") or "en").lower(),
        tool_output_chars=_int(source, "ATLAS_TOOL_OUTPUT_CHARS", 20000, minimum=500, maximum=1_000_000),
        local_task_files_dir=Path(local_files_raw) if local_files_raw else None,
        price_input_per_mtok=_float(source, "ATLAS_PRICE_INPUT_PER_MTOK", None, minimum=0.0),
        price_output_per_mtok=_float(source, "ATLAS_PRICE_OUTPUT_PER_MTOK", None, minimum=0.0),
        log_level=(_get(source, "ATLAS_LOG_LEVEL", "INFO") or "INFO").upper(),
        otel_enabled=_bool(source, "ATLAS_OTEL_ENABLED", False),
    )
    if settings.audio_backend not in {"local", "openai_compatible", "disabled"}:
        raise ConfigError("ATLAS_AUDIO_BACKEND debe ser 'local', 'openai_compatible' o 'disabled'")
    if settings.price_input_per_mtok is not None and settings.price_output_per_mtok is None:
        raise ConfigError("ATLAS_PRICE_OUTPUT_PER_MTOK es obligatorio si se configura ATLAS_PRICE_INPUT_PER_MTOK")
    if settings.price_output_per_mtok is not None and settings.price_input_per_mtok is None:
        raise ConfigError("ATLAS_PRICE_INPUT_PER_MTOK es obligatorio si se configura ATLAS_PRICE_OUTPUT_PER_MTOK")
    return settings


def require_model_ready(settings: Settings) -> None:
    """Validate the model section before running an agent task."""

    if settings.model_provider not in SUPPORTED_PROVIDERS:
        raise ConfigError(f"ATLAS_MODEL_PROVIDER no soportado: {settings.model_provider}")
    if not settings.model_id:
        raise ConfigError("ATLAS_MODEL_ID es obligatorio")
    if not settings.api_key:
        env_name = {
            "hf": "HF_TOKEN o ATLAS_API_KEY",
            "openai_compatible": "ATLAS_API_KEY o OPENAI_API_KEY",
            "litellm": "ATLAS_API_KEY",
        }[settings.model_provider]
        raise ConfigError(f"Falta la credencial del modelo: define {env_name}")
    if settings.model_provider == "openai_compatible" and not settings.api_base:
        raise ConfigError("ATLAS_API_BASE es obligatorio para el proveedor openai_compatible")


def vision_target(settings: Settings) -> tuple[str, str, str | None]:
    """Return (model, api_base, api_key) for the multimodal model."""

    model = settings.vision_model or settings.model_id
    base = settings.vision_api_base or settings.api_base or DEFAULT_OPENCODE_BASE
    key = settings.vision_api_key or settings.api_key
    return model, base.rstrip("/"), key


def audio_target(settings: Settings) -> tuple[str, str, str | None]:
    """Return (model, api_base, api_key) for the audio transcription backend."""

    return settings.audio_model, settings.audio_api_base.rstrip("/"), settings.audio_api_key


def with_overrides(settings: Settings, **changes: Any) -> Settings:
    """Return a copy with non-sensitive UI overrides applied."""

    allowed = {"model_provider", "model_id", "api_base", "temperature", "max_steps", "max_tokens"}
    filtered = {key: value for key, value in changes.items() if key in allowed and value is not None}
    if "temperature" in filtered:
        value = float(filtered["temperature"])
        if not 0.0 <= value <= 2.0:
            raise ConfigError("ATLAS_TEMPERATURE debe estar entre 0 y 2")
        filtered["temperature"] = value
    if "max_steps" in filtered:
        value = int(filtered["max_steps"])
        if not 1 <= value <= 50:
            raise ConfigError("ATLAS_MAX_STEPS debe estar entre 1 y 50")
        filtered["max_steps"] = value
    if "max_tokens" in filtered:
        value = int(filtered["max_tokens"])
        if not 1 <= value <= 384000:
            raise ConfigError("ATLAS_MAX_TOKENS debe estar entre 1 y 384000")
        filtered["max_tokens"] = value
    if "model_provider" in filtered and filtered["model_provider"] not in SUPPORTED_PROVIDERS:
        raise ConfigError("Proveedor de modelo no soportado")
    return replace(settings, **filtered)


def redacted_summary(settings: Settings) -> dict[str, Any]:
    """Non-sensitive configuration summary suitable for logs and UI."""

    return {
        "model_provider": settings.model_provider,
        "model_id": settings.model_id,
        "api_base": settings.api_base,
        "api_key_configured": bool(settings.api_key),
        "temperature": settings.temperature,
        "max_tokens": settings.max_tokens,
        "max_steps": settings.max_steps,
        "agent_type": settings.agent_type,
        "executor_type": settings.executor_type,
        "code_timeout_s": settings.code_timeout_s,
        "stockfish_configured": bool(settings.stockfish_path),
        "gaia_api_url": settings.gaia_api_url,
        "run_dir": str(settings.run_dir),
        "vision_model": settings.vision_model or settings.model_id,
        "audio_backend": settings.audio_backend,
        "audio_model": settings.audio_model if settings.audio_backend == "openai_compatible" else f"faster-whisper:{settings.audio_local_model}",
        "audio_key_configured": bool(settings.audio_api_key),
        "price_configured": settings.price_input_per_mtok is not None and settings.price_output_per_mtok is not None,
        "otel_enabled": settings.otel_enabled,
    }
