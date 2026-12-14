"""Provider-agnostic model adapter for smolagents."""

from __future__ import annotations

from typing import Any

from .config import ConfigError, Settings, require_model_ready


def build_model(settings: Settings, session_id: str) -> Any:
    """Create a smolagents model from settings.

    Supported providers:
    - ``hf``: Hugging Face Inference Providers via ``InferenceClientModel``
    - ``openai_compatible``: any OpenAI-compatible server via ``OpenAIModel``
    - ``litellm``: optional LiteLLM backend
    """

    require_model_ready(settings)
    common: dict[str, Any] = {
        "model_id": settings.model_id,
        "temperature": settings.temperature,
        "max_tokens": settings.max_tokens,
        "requests_per_minute": settings.requests_per_minute,
    }
    provider = settings.model_provider
    if provider == "hf":
        from smolagents import InferenceClientModel

        return InferenceClientModel(
            provider=settings.model_provider_name,
            token=settings.api_key,
            timeout=int(settings.gaia_timeout_s),
            **common,
        )
    if provider == "openai_compatible":
        from smolagents import OpenAIModel

        headers = {
            "User-Agent": settings.user_agent,
            "x-opencode-session": session_id,
        }
        return OpenAIModel(
            api_base=settings.api_base,
            api_key=settings.api_key,
            client_kwargs={"default_headers": headers},
            **common,
        )
    if provider == "litellm":
        try:
            from smolagents import LiteLLMModel
        except Exception as exc:
            raise ConfigError("El proveedor litellm requiere instalar el extra 'smolagents[litellm]'") from exc
        LiteLLMModel_CLS = LiteLLMModel
        return LiteLLMModel_CLS(
            api_base=settings.api_base,
            api_key=settings.api_key,
            **common,
        )
    raise ConfigError(f"Proveedor no soportado: {provider}")
