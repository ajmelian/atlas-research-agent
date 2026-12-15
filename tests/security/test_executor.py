from __future__ import annotations

import json

from atlas.agent import _default_agent_factory
from atlas.security.executor import code_agent_executor_kwargs, sanitized_executor_env
from atlas.tools.compute import PythonCalculatorTool


def test_calculator_executes_allowed_calculations(make_settings) -> None:
    tool = PythonCalculatorTool(make_settings())
    result = json.loads(tool.forward("import statistics\nstatistics.mean([2, 4, 6])"))
    assert result["ok"] is True
    assert result["output"] == 4
    rounds = json.loads(tool.forward("round(3.14159, 2)"))
    assert rounds["output"] == 3.14


def test_calculator_blocks_forbidden_imports_and_builtins(make_settings) -> None:
    tool = PythonCalculatorTool(make_settings())
    for code in (
        "import os\nos.getcwd()",
        "import subprocess\nsubprocess.run(['id'])",
        "import socket\nsocket.socket()",
        "open('/etc/passwd').read()",
        "__import__('os').getcwd()",
        "import random\nrandom._os.system('id')",
    ):
        result = json.loads(tool.forward(code))
        assert result["ok"] is False
        assert "error" in result
    empty = json.loads(tool.forward("   "))
    assert empty["ok"] is False


def test_calculator_rejects_oversized_code(make_settings) -> None:
    tool = PythonCalculatorTool(make_settings())
    result = json.loads(tool.forward("x = 1\n" * 2000))
    assert result["ok"] is False and result["error_type"] == "limit_exceeded"


def test_sanitized_executor_env_has_no_secrets(monkeypatch) -> None:
    monkeypatch.setenv("HF_TOKEN", "hf_supersecretvalue")
    monkeypatch.setenv("ATLAS_API_KEY", "oc_sk_supersecretvalue")
    env = sanitized_executor_env()
    assert "HF_TOKEN" not in env and "ATLAS_API_KEY" not in env
    assert "supersecret" not in json.dumps(env)


def test_code_agent_executor_configuration(make_settings) -> None:
    from atlas.security.executor import ExecutorConfigurationError

    local_kwargs = code_agent_executor_kwargs(make_settings(ATLAS_EXECUTOR_TYPE="local"))
    assert local_kwargs["executor_kwargs"]["timeout_seconds"] == 180
    docker_settings = make_settings(ATLAS_EXECUTOR_TYPE="docker")
    try:
        result = code_agent_executor_kwargs(docker_settings)
    except ExecutorConfigurationError as exc:
        assert "docker" in str(exc).lower()  # explicit failure when isolation cannot be guaranteed
    else:
        assert result["executor_kwargs"]["network"] is False


def test_default_agent_factory_does_not_authorize_os(make_settings) -> None:
    settings = make_settings()
    assert "os" not in settings.authorized_imports
    assert "subprocess" not in settings.authorized_imports
    assert "socket" not in settings.authorized_imports
    agent = _default_agent_factory(tools=[], model=object(), settings=settings, step_callback=lambda step: None)
    assert "os" not in agent.additional_authorized_imports
