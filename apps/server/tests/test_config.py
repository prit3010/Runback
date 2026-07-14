"""Backend configuration tests."""

from __future__ import annotations

from pathlib import Path

from runback_server.config import Settings


def test_runner_socket_path_accepts_runner_socket_alias(monkeypatch):
    monkeypatch.setenv("RUNBACK_RUNNER_SOCKET", "/tmp/runback-alias.sock")
    monkeypatch.delenv("RUNBACK_RUNNER_SOCKET_PATH", raising=False)

    assert Settings().runner_socket_path == Path("/tmp/runback-alias.sock")


def test_runner_socket_path_prefers_explicit_socket_path(monkeypatch):
    monkeypatch.setenv("RUNBACK_RUNNER_SOCKET", "/tmp/runback-alias.sock")
    monkeypatch.setenv("RUNBACK_RUNNER_SOCKET_PATH", "/tmp/runback-explicit.sock")

    assert Settings().runner_socket_path == Path("/tmp/runback-explicit.sock")
