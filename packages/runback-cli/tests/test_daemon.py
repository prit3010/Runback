"""Runner daemon tests."""
from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import uuid
from pathlib import Path

import anyio
import pytest
from runback.runner.daemon import RunnerDaemon


@pytest.fixture
def fake_claude(tmp_path: Path) -> Path:
    bin_dir = tmp_path / "fake-claude"
    bin_dir.mkdir()
    fake = bin_dir / "claude"
    fake.write_text(
        "#!/bin/sh\n"
        "if [ -n \"$RUNBACK_FAKE_CWD_CAPTURE\" ]; then pwd > \"$RUNBACK_FAKE_CWD_CAPTURE\"; fi\n"
        "if [ -n \"$RUNBACK_FAKE_ENV_CAPTURE\" ]; then env | sort > \"$RUNBACK_FAKE_ENV_CAPTURE\"; fi\n"
        "echo fake claude ran\n"
        "sleep 0.05\n"
    )
    fake.chmod(0o755)
    return bin_dir


def _send(sock: Path, body: dict[str, object]) -> dict[str, object]:
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    client.connect(str(sock))
    client.sendall((json.dumps(body) + "\n").encode())
    data = b""
    while not data.endswith(b"\n"):
        chunk = client.recv(4096)
        if not chunk:
            break
        data += chunk
    client.close()
    return json.loads(data.decode().strip())


async def _wait_socket(sock: Path) -> None:
    for _ in range(50):
        if sock.exists():
            return
        await anyio.sleep(0.05)
    raise AssertionError("socket not created")


@pytest.mark.anyio("asyncio")
async def test_start_run_provisions_worktree_and_spawns_claude(
    tmp_path: Path, tmp_git_repo: Path, fake_claude: Path, monkeypatch, httpx_mock
) -> None:
    monkeypatch.setenv("PATH", f"{fake_claude}:{os.environ['PATH']}")
    monkeypatch.setenv("RUNBACK_RUNTIME_ROOT", str(tmp_path / ".runback"))
    httpx_mock.add_response(
        method="POST",
        url="http://127.0.0.1:8000/api/runs",
        json={"id": "x"},
        status_code=201,
    )
    httpx_mock.add_response(
        method="POST",
        url=re.compile(r"http://127\.0\.0\.1:8000/api/runs/.*/checkpoints"),
        json={"id": "cp_x"},
        status_code=201,
    )
    httpx_mock.add_response(
        method="GET",
        url=re.compile(r"http://127\.0\.0\.1:8000/api/runs/.*/dag"),
        json={"nodes": []},
        status_code=200,
        is_reusable=True,
        is_optional=True,
    )
    sock = _short_socket()
    daemon = RunnerDaemon(socket_path=sock)
    async with anyio.create_task_group() as tg:
        tg.start_soon(daemon.serve_forever)
        await _wait_socket(sock)
        resp = await anyio.to_thread.run_sync(
            _send,
            sock,
            {
                "action": "start_run",
                "request_id": "rq1",
                "prompt": "hi",
                "repo_path": str(tmp_git_repo),
            },
        )
        assert resp["ok"] is True, resp
        ws = tmp_path / ".runback" / "runs" / str(resp["run_id"]) / "ws"
        assert (ws / "README.md").exists()
        assert int(resp["pid"]) > 0
        await daemon.stop()
        tg.cancel_scope.cancel()


@pytest.mark.anyio("asyncio")
async def test_start_run_from_repo_subdir_spawns_claude_in_matching_worktree_subdir(
    tmp_path: Path, tmp_git_repo: Path, fake_claude: Path, monkeypatch, httpx_mock
) -> None:
    demo_dir = tmp_git_repo / "demos" / "backlog"
    demo_dir.mkdir(parents=True)
    (demo_dir / "package.json").write_text("{}\n")
    (demo_dir / ".gitignore").write_text("node_modules/\n")
    subprocess.run(["git", "add", "demos/backlog/package.json", "demos/backlog/.gitignore"], cwd=tmp_git_repo, check=True)
    subprocess.run(
        ["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "demo-subdir"],
        cwd=tmp_git_repo,
        check=True,
    )
    (demo_dir / "node_modules" / ".bin").mkdir(parents=True)
    (demo_dir / "node_modules" / ".bin" / "jest").write_text("#!/bin/sh\n")
    cwd_capture = tmp_path / "claude-cwd.txt"
    monkeypatch.setenv("PATH", f"{fake_claude}:{os.environ['PATH']}")
    monkeypatch.setenv("RUNBACK_RUNTIME_ROOT", str(tmp_path / ".runback"))
    monkeypatch.setenv("RUNBACK_FAKE_CWD_CAPTURE", str(cwd_capture))
    httpx_mock.add_response(
        method="POST",
        url="http://127.0.0.1:8000/api/runs",
        json={"id": "x"},
        status_code=201,
    )
    httpx_mock.add_response(
        method="POST",
        url=re.compile(r"http://127\.0\.0\.1:8000/api/runs/.*/checkpoints"),
        json={"id": "cp_x"},
        status_code=201,
    )
    httpx_mock.add_response(
        method="GET",
        url=re.compile(r"http://127\.0\.0\.1:8000/api/runs/.*/dag"),
        json={"nodes": []},
        status_code=200,
        is_reusable=True,
        is_optional=True,
    )
    sock = _short_socket()
    daemon = RunnerDaemon(socket_path=sock)
    async with anyio.create_task_group() as tg:
        tg.start_soon(daemon.serve_forever)
        await _wait_socket(sock)
        resp = await anyio.to_thread.run_sync(
            _send,
            sock,
            {
                "action": "start_run",
                "request_id": "rq_subdir",
                "prompt": "hi",
                "repo_path": str(demo_dir),
            },
        )
        assert resp["ok"] is True, resp
        for _ in range(50):
            if cwd_capture.exists():
                break
            await anyio.sleep(0.05)
        ws = tmp_path / ".runback" / "runs" / str(resp["run_id"]) / "ws"
        assert cwd_capture.read_text().strip() == str(ws / "demos" / "backlog")
        assert (ws / "demos" / "backlog" / "node_modules" / ".bin" / "jest").exists()
        await daemon.stop()
        tg.cancel_scope.cancel()


@pytest.mark.anyio("asyncio")
async def test_start_run_forwards_invocation_env_to_spawned_claude(
    tmp_path: Path, tmp_git_repo: Path, fake_claude: Path, monkeypatch, httpx_mock
) -> None:
    env_capture = tmp_path / "claude-env.txt"
    monkeypatch.setenv("PATH", f"{fake_claude}:{os.environ['PATH']}")
    monkeypatch.setenv("RUNBACK_RUNTIME_ROOT", str(tmp_path / ".runback"))
    monkeypatch.setenv("RUNBACK_FAKE_ENV_CAPTURE", str(env_capture))
    httpx_mock.add_response(
        method="POST",
        url="http://127.0.0.1:8000/api/runs",
        json={"id": "x"},
        status_code=201,
    )
    httpx_mock.add_response(
        method="POST",
        url=re.compile(r"http://127\.0\.0\.1:8000/api/runs/.*/checkpoints"),
        json={"id": "cp_x"},
        status_code=201,
    )
    httpx_mock.add_response(
        method="GET",
        url=re.compile(r"http://127\.0\.0\.1:8000/api/runs/.*/dag"),
        json={"nodes": []},
        status_code=200,
        is_reusable=True,
        is_optional=True,
    )
    sock = _short_socket()
    daemon = RunnerDaemon(socket_path=sock)
    async with anyio.create_task_group() as tg:
        tg.start_soon(daemon.serve_forever)
        await _wait_socket(sock)
        resp = await anyio.to_thread.run_sync(
            _send,
            sock,
            {
                "action": "start_run",
                "request_id": "rq_env",
                "prompt": "hi",
                "repo_path": str(tmp_git_repo),
                "env": {
                    "PATH": "/tmp/demo-bin:/usr/bin:/bin",
                    "RUNBACK_FIXTURE_DIR": "/tmp/research/fixtures",
                    "RUNBACK_DEMO_RESEARCH_DIR": "/tmp/research",
                },
            },
        )
        assert resp["ok"] is True, resp
        for _ in range(50):
            if env_capture.exists():
                break
            await anyio.sleep(0.05)
        env_lines = env_capture.read_text().splitlines()
        assert "PATH=/tmp/demo-bin:/usr/bin:/bin" in env_lines
        assert "RUNBACK_FIXTURE_DIR=/tmp/research/fixtures" in env_lines
        assert "RUNBACK_DEMO_RESEARCH_DIR=/tmp/research" in env_lines
        await daemon.stop()
        tg.cancel_scope.cancel()


@pytest.mark.anyio("asyncio")
async def test_replay_without_active_state_reconstructs_original_launch_subdir(
    tmp_path: Path, tmp_git_repo: Path, fake_claude: Path, monkeypatch, httpx_mock
) -> None:
    demo_dir = tmp_git_repo / "demos" / "backlog"
    demo_dir.mkdir(parents=True)
    (demo_dir / "package.json").write_text("{}\n")
    subprocess.run(["git", "add", "demos/backlog/package.json"], cwd=tmp_git_repo, check=True)
    subprocess.run(
        ["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "demo-subdir"],
        cwd=tmp_git_repo,
        check=True,
    )
    cwd_capture = tmp_path / "claude-cwd.txt"
    monkeypatch.setenv("PATH", f"{fake_claude}:{os.environ['PATH']}")
    monkeypatch.setenv("RUNBACK_RUNTIME_ROOT", str(tmp_path / ".runback"))
    monkeypatch.setenv("RUNBACK_FAKE_CWD_CAPTURE", str(cwd_capture))
    httpx_mock.add_response(
        method="POST",
        url="http://127.0.0.1:8000/api/runs",
        json={"id": "x"},
        status_code=201,
    )
    httpx_mock.add_response(
        method="POST",
        url=re.compile(r"http://127\.0\.0\.1:8000/api/runs/.*/checkpoints"),
        json={"id": "cp_x"},
        status_code=201,
    )
    httpx_mock.add_response(
        method="GET",
        url=re.compile(r"http://127\.0\.0\.1:8000/api/runs/.*/dag"),
        json={"nodes": []},
        status_code=200,
        is_reusable=True,
        is_optional=True,
    )
    sock = _short_socket()
    daemon = RunnerDaemon(socket_path=sock)
    async with anyio.create_task_group() as tg:
        tg.start_soon(daemon.serve_forever)
        await _wait_socket(sock)
        start = await anyio.to_thread.run_sync(
            _send,
            sock,
            {
                "action": "start_run",
                "request_id": "rq_subdir_start",
                "prompt": "hi",
                "repo_path": str(demo_dir),
            },
        )
        assert start["ok"] is True, start
        for _ in range(50):
            if cwd_capture.exists():
                break
            await anyio.sleep(0.05)
        run_id = str(start["run_id"])
        ws = tmp_path / ".runback" / "runs" / run_id / "ws"
        cwd_capture.unlink()
        daemon._active.clear()

        replay = await anyio.to_thread.run_sync(
            _send,
            sock,
            {
                "action": "replay",
                "request_id": "rq_subdir_replay",
                "run_id": run_id,
                "workspace_path": str(ws),
                "repo_path": str(demo_dir),
                "git_ref": f"refs/runback/{run_id}/0",
                "new_branch_id": "branch_replay",
                "resume_prompt": "fix it",
            },
        )
        assert replay["ok"] is True, replay
        for _ in range(50):
            if cwd_capture.exists():
                break
            await anyio.sleep(0.05)
        assert cwd_capture.read_text().strip() == str(ws / "demos" / "backlog")
        await daemon.stop()
        tg.cancel_scope.cancel()


@pytest.mark.anyio("asyncio")
async def test_daemon_sends_heartbeats(tmp_path: Path, monkeypatch, httpx_mock) -> None:
    monkeypatch.setenv("RUNBACK_RUNTIME_ROOT", str(tmp_path / ".runback"))
    httpx_mock.add_response(
        method="POST",
        url="http://127.0.0.1:8000/api/runners/heartbeat",
        json={"id": "runner_test"},
        status_code=200,
        is_reusable=True,
    )
    sock = _short_socket()
    daemon = RunnerDaemon(socket_path=sock, runner_id="runner_test", heartbeat_interval=0.05)
    async with anyio.create_task_group() as tg:
        tg.start_soon(daemon.serve_forever)
        await _wait_socket(sock)
        for _ in range(50):
            if httpx_mock.get_requests(url="http://127.0.0.1:8000/api/runners/heartbeat"):
                break
            await anyio.sleep(0.05)
        await daemon.stop()
        tg.cancel_scope.cancel()
    requests = httpx_mock.get_requests(url="http://127.0.0.1:8000/api/runners/heartbeat")
    assert requests, "daemon never sent a heartbeat"
    body = json.loads(requests[0].content)
    assert body["runner_id"] == "runner_test"
    assert body["status"] == "online"


@pytest.mark.anyio("asyncio")
async def test_stop_request_terminates_daemon(tmp_path: Path) -> None:
    sock = _short_socket()
    daemon = RunnerDaemon(socket_path=sock)
    async with anyio.create_task_group() as tg:
        tg.start_soon(daemon.serve_forever)
        await _wait_socket(sock)
        resp = await anyio.to_thread.run_sync(
            _send,
            sock,
            {"action": "stop", "request_id": "rq_stop"},
        )
        assert resp["ok"] is True
        tg.cancel_scope.cancel()
def _short_socket() -> Path:
    return Path(f"/tmp/runback-daemon-{uuid.uuid4().hex}.sock")
