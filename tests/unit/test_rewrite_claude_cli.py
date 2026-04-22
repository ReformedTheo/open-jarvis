"""ClaudeCLIRewriter subprocess edges. No real `claude` binary invoked."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from typing import Any

import pytest

from open_jarvis.stages import rewrite_claude_cli
from open_jarvis.stages.rewrite_claude_cli import SYSTEM_PROMPT, ClaudeCLIRewriter


@dataclass
class FakeCompleted:
    returncode: int = 0
    stdout: str = ""
    stderr: str = ""


def _patch_claude_found(monkeypatch: pytest.MonkeyPatch, found: bool = True) -> None:
    monkeypatch.setattr(
        rewrite_claude_cli.shutil,
        "which",
        lambda name: "/fake/claude" if found else None,
    )


def test_empty_transcript_short_circuits_without_subprocess(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[Any] = []
    monkeypatch.setattr(
        rewrite_claude_cli.subprocess, "run", lambda *a, **kw: calls.append((a, kw))
    )
    _patch_claude_found(monkeypatch)

    assert ClaudeCLIRewriter().rewrite("") == ""
    assert ClaudeCLIRewriter().rewrite("   \n\t") == ""
    assert calls == []


def test_missing_claude_binary_raises_runtime_error(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_claude_found(monkeypatch, found=False)
    with pytest.raises(RuntimeError, match="not found on PATH"):
        ClaudeCLIRewriter().rewrite("something")


def test_happy_path_returns_stripped_stdout(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_claude_found(monkeypatch)
    captured: dict = {}

    def fake_run(cmd, **kw: Any) -> FakeCompleted:
        captured["cmd"] = cmd
        captured["kw"] = kw
        return FakeCompleted(returncode=0, stdout="  polished prompt  \n")

    monkeypatch.setattr(rewrite_claude_cli.subprocess, "run", fake_run)

    out = ClaudeCLIRewriter(timeout=12).rewrite("rambling speech")
    assert out == "polished prompt"
    assert captured["cmd"][0] == "claude"
    assert captured["cmd"][1] == "-p"
    assert captured["cmd"][2] == "rambling speech"
    assert captured["cmd"][3] == "--append-system-prompt"
    assert captured["cmd"][4] == SYSTEM_PROMPT
    assert captured["kw"]["timeout"] == 12
    assert captured["kw"]["capture_output"] is True
    assert captured["kw"]["text"] is True
    assert captured["kw"]["check"] is False


def test_non_zero_exit_surfaces_stderr(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_claude_found(monkeypatch)
    monkeypatch.setattr(
        rewrite_claude_cli.subprocess,
        "run",
        lambda *a, **kw: FakeCompleted(returncode=2, stderr="usage limit reached"),
    )
    with pytest.raises(RuntimeError, match=r"claude CLI exited 2: usage limit reached"):
        ClaudeCLIRewriter().rewrite("hello")


def test_non_zero_exit_with_empty_stderr_uses_placeholder(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_claude_found(monkeypatch)
    monkeypatch.setattr(
        rewrite_claude_cli.subprocess,
        "run",
        lambda *a, **kw: FakeCompleted(returncode=1, stderr=""),
    )
    with pytest.raises(RuntimeError, match="unknown error"):
        ClaudeCLIRewriter().rewrite("hi")


def test_timeout_expired_surfaces_as_runtime_error(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_claude_found(monkeypatch)

    def fake_run(*a: Any, **kw: Any) -> None:
        raise subprocess.TimeoutExpired(cmd=a[0], timeout=kw.get("timeout", 0))

    monkeypatch.setattr(rewrite_claude_cli.subprocess, "run", fake_run)

    with pytest.raises(RuntimeError, match="timed out after 42s"):
        ClaudeCLIRewriter(timeout=42).rewrite("hi")


def test_empty_stdout_on_success_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_claude_found(monkeypatch)
    monkeypatch.setattr(
        rewrite_claude_cli.subprocess,
        "run",
        lambda *a, **kw: FakeCompleted(returncode=0, stdout="   "),
    )
    with pytest.raises(RuntimeError, match="returned empty output"):
        ClaudeCLIRewriter().rewrite("hi")


def test_custom_system_prompt_is_forwarded(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_claude_found(monkeypatch)
    captured: dict = {}

    def fake_run(cmd, **kw: Any) -> FakeCompleted:
        captured["cmd"] = cmd
        return FakeCompleted(returncode=0, stdout="ok")

    monkeypatch.setattr(rewrite_claude_cli.subprocess, "run", fake_run)
    ClaudeCLIRewriter(system_prompt="BE TERSE").rewrite("hi")
    assert captured["cmd"][-1] == "BE TERSE"
