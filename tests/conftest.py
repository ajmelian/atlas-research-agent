from __future__ import annotations

import socket
from collections.abc import Callable

import pytest

from atlas.config import Settings, load_settings


@pytest.fixture(autouse=True)
def block_real_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prevent accidental real HTTP calls from the test-suite."""

    def _blocked(*args: object, **kwargs: object) -> None:
        raise RuntimeError("Real network access is blocked in automated tests; use local doubles")

    monkeypatch.setattr(socket.socket, "connect", _blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", _blocked)
    monkeypatch.setattr(socket, "create_connection", _blocked)


@pytest.fixture
def make_settings(tmp_path: object) -> Callable[..., Settings]:
    def _make(**env: str) -> Settings:
        base = {
            "ATLAS_API_KEY": "test-key",
            "ATLAS_RUN_DIR": str(tmp_path) + "/runs",  # type: ignore[operator]
        }
        base.update({key: str(value) for key, value in env.items()})
        return load_settings(base)

    return _make
