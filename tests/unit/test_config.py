from __future__ import annotations

import pytest

from atlas.config import (
    ConfigError,
    audio_target,
    load_settings,
    redacted_summary,
    require_model_ready,
    vision_target,
    with_overrides,
)


def test_defaults_target_opencode_go_deepseek(tmp_path) -> None:
    settings = load_settings({"ATLAS_RUN_DIR": str(tmp_path)})
    assert settings.model_provider == "openai_compatible"
    assert settings.model_id == "deepseek-v4.1-flash"
    assert settings.api_base == "https://opencode.ai/inference/go/openai/v1"
    assert settings.api_key is None
    assert settings.audio_api_base == "https://router.huggingface.co/v1"
    assert settings.audio_model == "openai/whisper-large-v3-turbo"


def test_require_model_ready_names_missing_variable() -> None:
    settings = load_settings({})
    with pytest.raises(ConfigError, match="ATLAS_API_KEY"):
        require_model_ready(settings)


def test_require_model_ready_accepts_openai_fallback() -> None:
    settings = load_settings({"OPENAI_API_KEY": "sk-test-1234567890"})
    require_model_ready(settings)
    assert settings.api_key == "sk-test-1234567890"


def test_hf_provider_uses_hf_token_fallback() -> None:
    settings = load_settings({"ATLAS_MODEL_PROVIDER": "hf", "HF_TOKEN": "hf_abcdefghijkl"})
    require_model_ready(settings)
    assert settings.api_base is None
    assert settings.api_key == "hf_abcdefghijkl"


def test_invalid_provider_and_ranges() -> None:
    with pytest.raises(ConfigError):
        load_settings({"ATLAS_MODEL_PROVIDER": "unknown"})
    with pytest.raises(ConfigError):
        load_settings({"ATLAS_MAX_STEPS": "0"})
    with pytest.raises(ConfigError):
        load_settings({"ATLAS_TEMPERATURE": "3"})
    with pytest.raises(ConfigError):
        load_settings({"ATLAS_AGENT_TYPE": "magic"})
    with pytest.raises(ConfigError):
        load_settings({"ATLAS_PRICE_INPUT_PER_MTOK": "0.15"})


def test_redacted_summary_never_exposes_secret() -> None:
    settings = load_settings({"ATLAS_API_KEY": "oc_sk_supersecretvalue", "ATLAS_RUN_DIR": "/tmp/x"})
    summary = redacted_summary(settings)
    assert summary["api_key_configured"] is True
    assert "oc_sk_supersecretvalue" not in str(summary)


def test_with_overrides_validates_and_applies() -> None:
    settings = load_settings({"ATLAS_API_KEY": "k"})
    updated = with_overrides(settings, model_id="other-model", temperature=0.5, max_steps=5, ignored="x")
    assert updated.model_id == "other-model"
    assert updated.temperature == 0.5
    assert updated.max_steps == 5
    with pytest.raises(ConfigError):
        with_overrides(settings, max_steps=-1)
    with pytest.raises(ConfigError):
        with_overrides(settings, model_provider="bogus")


def test_vision_and_audio_target_defaults() -> None:
    settings = load_settings(
        {"ATLAS_API_KEY": "main-key", "ATLAS_AUDIO_API_KEY": "audio-key", "ATLAS_VISION_MODEL": "vision-x"}
    )
    assert vision_target(settings) == ("vision-x", "https://opencode.ai/inference/go/openai/v1", "main-key")
    assert audio_target(settings)[2] == "audio-key"
