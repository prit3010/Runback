"""Tests for configurable demo script helpers."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


def _fake_executable(path: Path, body: str) -> None:
    path.write_text("#!/bin/sh\n" + body)
    path.chmod(0o755)


def test_preflight_stack_uses_configured_backend_and_web_urls(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    calls = tmp_path / "curl-calls.txt"
    _fake_executable(
        bin_dir / "curl",
        f"printf '%s\\n' \"$*\" >> {calls}\nexit 0\n",
    )
    _fake_executable(bin_dir / "claude", "exit 0\n")
    _fake_executable(bin_dir / "uv", "exit 0\n")

    env = {
        **os.environ,
        "PATH": str(bin_dir),
        "RUNBACK_BACKEND_URL": "http://127.0.0.1:8775",
        "RUNBACK_WEB_URL": "http://127.0.0.1:3002",
    }
    script = f". {REPO_ROOT / 'scripts' / '_lib.sh'}; rb_preflight_stack"
    result = subprocess.run(
        ["/bin/bash", "-c", script],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    logged_calls = calls.read_text()
    assert "http://127.0.0.1:8775/api/runs" in logged_calls
    assert "http://127.0.0.1:3002" in logged_calls


def test_demo_1_prompt_is_short_and_rerunnable(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    captured = tmp_path / "runback-args.txt"

    _fake_executable(bin_dir / "bash", "exit 0\n")
    _fake_executable(bin_dir / "claude", "exit 0\n")
    _fake_executable(bin_dir / "curl", "exit 0\n")
    _fake_executable(
        bin_dir / "runback",
        f"printf '%s\\n' \"$*\" > {captured}\nexit 0\n",
    )

    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "RUNBACK_BACKEND_URL": "http://127.0.0.1:8775",
        "RUNBACK_WEB_URL": "http://127.0.0.1:3002",
        "RUNBACK_DEMO_TICKET_LIMIT": "2",
    }
    result = subprocess.run(
        ["/bin/sh", str(REPO_ROOT / "scripts" / "demo-1.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    prompt = captured.read_text()
    assert "Process exactly 2 tickets" in prompt
    assert "git checkout -B fix/issue-N" in prompt
    assert "Do not run git push" in prompt
    assert "Do not run the full npm test suite in short mode" in prompt
    assert "git checkout -b" in prompt


def test_demo_2_prompt_adds_replay_gate_after_fixture_reads(tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    captured = tmp_path / "runback-args.txt"

    _fake_executable(bin_dir / "bash", "exit 0\n")
    _fake_executable(bin_dir / "claude", "exit 0\n")
    _fake_executable(bin_dir / "curl", "exit 0\n")
    _fake_executable(
        bin_dir / "runback",
        f"printf '%s\\n' \"$*\" > {captured}\nexit 0\n",
    )

    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "RUNBACK_BACKEND_URL": "http://127.0.0.1:8775",
        "RUNBACK_WEB_URL": "http://127.0.0.1:3002",
        "RUNBACK_DEMO_PAGE_LIMIT": "2",
    }
    result = subprocess.run(
        ["/bin/sh", str(REPO_ROOT / "scripts" / "demo-2.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    prompt = captured.read_text()
    normalized_prompt = " ".join(prompt.split())
    assert "process only the first 2 URLs" in normalized_prompt
    assert "Synthesize the 5 summaries" not in normalized_prompt
    assert 'exec "$RUNBACK_DEMO_RESEARCH_DIR/validate-report.sh" report.md' in normalized_prompt
    assert "after writing report.md and before posting to Slack" in normalized_prompt
    assert "If validation fails, stop immediately" in normalized_prompt
    assert "During replay, fix only report.md" in normalized_prompt
    assert "If report.md exists in the replay workspace" in normalized_prompt
    assert "If report.md is missing or incomplete" in normalized_prompt
    assert "Before report.md exists, do not run Bash diagnostics" in normalized_prompt
    assert "Use Read for urls.txt and fixture HTML" in normalized_prompt


def test_demo_2_report_validator_requires_replay_marker(tmp_path: Path) -> None:
    validator = REPO_ROOT / "demos" / "research" / "validate-report.sh"
    demo_dir = tmp_path / "demo"
    slack_dir = demo_dir / ".fake-slack"
    slack_dir.mkdir(parents=True)
    report = tmp_path / "report.md"
    report.write_text(
        "# Competitive digest\n\n"
        "## Launches\n\n- Alpha launched.\n\n"
        "## Funding & Hiring\n\n- Beta hired.\n\n"
        "## Trends\n\n- Usage is rising.\n",
    )
    env = {**os.environ, "RUNBACK_DEMO_RESEARCH_DIR": str(demo_dir)}

    first_pass = subprocess.run(
        ["/bin/sh", str(validator), str(report)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert first_pass.returncode == 1
    assert "deterministic first-pass replay gate" in first_pass.stderr

    missing_marker = subprocess.run(
        ["/bin/sh", str(validator), str(report)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert missing_marker.returncode == 1
    assert "Runback-Replay-Ready: true" in missing_marker.stderr

    report.write_text(report.read_text() + "\nRunback-Replay-Ready: true\n")
    ready = subprocess.run(
        ["/bin/sh", str(validator), str(report)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert ready.returncode == 0, ready.stderr
    assert "report ready for Slack publish" in ready.stdout
