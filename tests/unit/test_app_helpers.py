from __future__ import annotations

from types import SimpleNamespace

import app as app_module

from atlas.config import ConfigError, load_settings


def _settings(tmp_path, **extra):
    env = {"ATLAS_API_KEY": "oc_sk_supersecretvalue", "ATLAS_RUN_DIR": str(tmp_path / "runs")}
    env.update(extra)
    return load_settings(env)


def test_effective_settings_applies_non_sensitive_overrides(tmp_path) -> None:
    base = _settings(tmp_path)
    updated = app_module.effective_settings(base, "hf", "Qwen/test", "", 0.25, 7, 2048)
    assert updated.model_provider == "hf"
    assert updated.model_id == "Qwen/test"
    assert updated.api_base == base.api_base
    assert updated.temperature == 0.25 and updated.max_steps == 7 and updated.max_tokens == 2048
    assert updated.api_key == base.api_key


def test_config_summary_redacts_secret(tmp_path) -> None:
    summary = app_module.config_summary_markdown(_settings(tmp_path))
    assert "oc_sk_supersecretvalue" not in summary
    assert "Credencial configurada: sí" in summary
    assert "deepseek-v4.1-flash" in summary


def test_oauth_enabled_respects_explicit_override(monkeypatch) -> None:
    monkeypatch.delenv("SPACE_ID", raising=False)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setenv("ATLAS_ENABLE_OAUTH", "true")
    assert app_module.oauth_enabled() is True
    monkeypatch.setenv("ATLAS_ENABLE_OAUTH", "false")
    assert app_module.oauth_enabled() is False


def test_format_helpers_and_empty_rows() -> None:
    assert app_module.format_tokens(None, None) == "no disponible"
    assert app_module.format_tokens(10, None) == "10 / ?"
    assert app_module.format_tokens(10, 20) == "10 / 20"
    assert app_module.table_rows([]) == []


def test_build_demo_constructs_interface_without_secrets(tmp_path, monkeypatch) -> None:
    import gradio as gr

    monkeypatch.setenv("ATLAS_ENABLE_OAUTH", "false")
    settings = _settings(tmp_path)
    demo = app_module.build_demo(settings)
    assert isinstance(demo, gr.Blocks)
    assert demo.title == "ATLAS Research Agent"


def test_run_single_reports_missing_question_and_invalid_config(tmp_path) -> None:
    settings = _settings(tmp_path)
    empty = app_module.run_single(settings, question="   ")
    assert empty["ok"] is False
    assert "Introduce una pregunta" in empty["detail"]

    bad = load_settings({"ATLAS_RUN_DIR": str(tmp_path / "runs")})
    outcome = app_module.run_single(bad, question="Any question?")
    assert outcome["ok"] is False
    assert "Configuración incompleta" in outcome["detail"]


def test_effective_settings_rejects_invalid_provider(tmp_path) -> None:
    base = _settings(tmp_path)
    try:
        app_module.effective_settings(base, "bogus", "m", "http://x", 0.0, 5, 100)
    except ConfigError:
        pass
    else:  # pragma: no cover
        raise AssertionError("expected ConfigError")


def test_profile_username_falls_back_to_name() -> None:
    assert app_module.profile_username(SimpleNamespace(name="fallback")) == "fallback"
    assert app_module.profile_username(SimpleNamespace(username="  ")) is None
