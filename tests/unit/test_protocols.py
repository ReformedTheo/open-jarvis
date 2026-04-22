"""Each registered default impl must satisfy its Protocol at runtime."""

from __future__ import annotations

from open_jarvis import stages  # noqa: F401 — triggers registration
from open_jarvis.protocols import (
    AudioSource,
    HotkeyListener,
    OutputSink,
    PromptRewriter,
    Transcriber,
)
from open_jarvis.registry import build


def test_audio_default_satisfies_audio_source() -> None:
    assert isinstance(build("audio"), AudioSource)


def test_hotkey_default_satisfies_hotkey_listener() -> None:
    assert isinstance(build("hotkey"), HotkeyListener)


def test_transcriber_default_satisfies_transcriber() -> None:
    assert isinstance(build("transcriber"), Transcriber)


def test_rewriter_default_satisfies_prompt_rewriter() -> None:
    assert isinstance(build("rewriter"), PromptRewriter)


def test_sink_default_satisfies_output_sink() -> None:
    assert isinstance(build("sink"), OutputSink)


def test_plain_object_does_not_satisfy_audio_source() -> None:
    assert not isinstance(object(), AudioSource)
