"""Shared test fixtures.

Key design choices:
- Pipeline tests run the worker "thread" synchronously via a monkeypatched
  `threading.Thread` so asserts land deterministically.
- No test imports `sounddevice` / `pynput` at collection time — those drag in
  native libs that are fine on mac runners but we keep test startup cheap.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest


class FakeAudio:
    """AudioSource double — returns a canned wav path on stop()."""

    def __init__(self, wav_path: str | None = "/tmp/fake.wav") -> None:
        self.wav_path = wav_path
        self.start_calls = 0
        self.stop_calls = 0
        self.start_exc: BaseException | None = None
        self.stop_exc: BaseException | None = None

    def start(self) -> None:
        self.start_calls += 1
        if self.start_exc:
            raise self.start_exc

    def stop(self) -> str | None:
        self.stop_calls += 1
        if self.stop_exc:
            raise self.stop_exc
        return self.wav_path


class FakeTranscriber:
    """Transcriber double — returns preset text."""

    def __init__(self, text: str = "hello world") -> None:
        self.text = text
        self.calls: list[str] = []

    def transcribe(self, wav_path: str) -> str:
        self.calls.append(wav_path)
        return self.text


class FakeRewriter:
    """PromptRewriter double — echoes transcript wrapped with a marker."""

    def __init__(self, output: str | None = None, exc: BaseException | None = None) -> None:
        self.output = output
        self.exc = exc
        self.calls: list[str] = []

    def rewrite(self, transcript: str) -> str:
        self.calls.append(transcript)
        if self.exc:
            raise self.exc
        return self.output if self.output is not None else f"[rewritten] {transcript}"


class FakeSink:
    """OutputSink double — records deliveries in memory."""

    def __init__(self) -> None:
        self.delivered: list[str] = []

    def deliver(self, text: str) -> None:
        self.delivered.append(text)


class SyncThread:
    """Thread replacement that runs `target` immediately in-line.

    Makes Pipeline's fire-and-forget worker deterministic for tests.
    """

    def __init__(self, target: Callable[..., None], args: tuple = (), daemon: bool = True) -> None:
        self._target = target
        self._args = args

    def start(self) -> None:
        self._target(*self._args)


@pytest.fixture
def fake_audio() -> FakeAudio:
    return FakeAudio()


@pytest.fixture
def fake_transcriber() -> FakeTranscriber:
    return FakeTranscriber()


@pytest.fixture
def fake_rewriter() -> FakeRewriter:
    return FakeRewriter()


@pytest.fixture
def fake_sink() -> FakeSink:
    return FakeSink()


@pytest.fixture
def sync_threads(monkeypatch: pytest.MonkeyPatch) -> None:
    """Replace threading.Thread inside open_jarvis.pipeline with a sync runner."""
    from open_jarvis import pipeline as pipeline_mod

    monkeypatch.setattr(pipeline_mod.threading, "Thread", SyncThread)


@pytest.fixture
def no_unlink(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Capture os.unlink calls inside the pipeline without touching disk."""
    from open_jarvis import pipeline as pipeline_mod

    captured: list[str] = []

    def _fake_unlink(path: str) -> None:
        captured.append(path)

    monkeypatch.setattr(pipeline_mod.os, "unlink", _fake_unlink)
    return captured


@pytest.fixture(autouse=True)
def _reset_registry():
    """Snapshot registry before each test; restore after. Keeps cross-test isolation."""
    from open_jarvis import registry

    saved_registry = {k: dict(v) for k, v in registry._registry.items()}
    saved_defaults = dict(registry._defaults)
    yield
    for k in registry._registry:
        registry._registry[k].clear()
        registry._registry[k].update(saved_registry.get(k, {}))
    registry._defaults.clear()
    registry._defaults.update(saved_defaults)


@pytest.fixture
def clean_registry(_reset_registry):
    """Wipe registry for this test. Outer autouse fixture restores state after teardown."""
    from open_jarvis import registry

    for k in registry._registry:
        registry._registry[k].clear()
    registry._defaults.clear()


# Guard: accidental real keyboard listener instantiation fails loudly in tests.
@pytest.fixture(autouse=True)
def _block_real_keyboard_listener(monkeypatch: pytest.MonkeyPatch) -> None:
    try:
        from pynput import keyboard  # noqa: F401
    except Exception:
        return  # pynput not importable in this env — nothing to guard

    def _boom(*_a: object, **_kw: object) -> None:
        raise AssertionError("tests must not start a real pynput keyboard.Listener")

    monkeypatch.setattr("pynput.keyboard.Listener", _boom)


# Guard: accidental real subprocess invocation in unit tests.
@pytest.fixture
def no_subprocess(monkeypatch: pytest.MonkeyPatch):
    """Opt-in fixture — replaces subprocess.run in the rewriter module."""
    from open_jarvis.stages import rewrite_claude_cli

    def _boom(*_a: object, **_kw: object) -> None:
        raise AssertionError("tests must monkeypatch subprocess.run explicitly")

    monkeypatch.setattr(rewrite_claude_cli.subprocess, "run", _boom)
