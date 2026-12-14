from __future__ import annotations

import pytest

from atlas.config import ConfigError
from atlas.models import build_model


class _FakeModel:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


def test_openai_compatible_uses_custom_headers(monkeypatch, make_settings) -> None:
    import smolagents

    captured = {}

    def fake_openai_model(**kwargs):
        captured.update(kwargs)
        return _FakeModel(**kwargs)

    monkeypatch.setattr(smolagents, "OpenAIModel", fake_openai_model)
    settings = make_settings(ATLAS_API_KEY="oc_sk_testkey", ATLAS_MODEL_ID="deepseek-v4.1-flash")
    build_model(settings, "session-123")
    assert captured["api_base"] == "https://opencode.ai/inference/go/openai/v1"
    assert captured["model_id"] == "deepseek-v4.1-flash"
    assert captured["api_key"] == "oc_sk_testkey"
    assert captured["client_kwargs"]["default_headers"]["x-opencode-session"] == "session-123"
    assert "User-Agent" in captured["client_kwargs"]["default_headers"]


def test_hf_provider_uses_inference_client_model(monkeypatch) -> None:
    import smolagents

    captured = {}

    def fake_inference(**kwargs):
        captured.update(kwargs)
        return _FakeModel(**kwargs)

    monkeypatch.setattr(smolagents, "InferenceClientModel", fake_inference)
    from atlas.config import load_settings

    settings = load_settings(
        {"ATLAS_MODEL_PROVIDER": "hf", "ATLAS_MODEL_ID": "Qwen/test", "HF_TOKEN": "hf_abcdefghijkl"}
    )
    build_model(settings, "s1")
    assert captured["model_id"] == "Qwen/test"
    assert captured["token"] == "hf_abcdefghijkl"


def test_missing_key_raises_config_error() -> None:
    from atlas.config import load_settings

    with pytest.raises(ConfigError):
        build_model(load_settings({}), "s1")
