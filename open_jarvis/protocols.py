"""Stage contracts. Each pipeline stage is a Protocol so impls are swappable.

PEP 544 structural typing: implementations need only match the signatures,
no inheritance required. `@runtime_checkable` enables `isinstance()` tests
for smoke verification.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol, runtime_checkable


@runtime_checkable
class AudioSource(Protocol):
    """Captures microphone audio while `start`/`stop` bracket a session."""

    def start(self) -> None: ...

    def stop(self) -> str | None:
        """Return a path to a WAV file, or None if no audio was captured."""
        ...


@runtime_checkable
class HotkeyListener(Protocol):
    """Blocks the calling thread; invokes callbacks on hotkey press/release."""

    def run(
        self,
        on_press: Callable[[], None],
        on_release: Callable[[], None],
    ) -> None: ...


@runtime_checkable
class Transcriber(Protocol):
    """Converts a WAV file path to a text transcript."""

    def transcribe(self, wav_path: str) -> str: ...


@runtime_checkable
class PromptRewriter(Protocol):
    """Rewrites a raw transcript into a polished prompt."""

    def rewrite(self, transcript: str) -> str: ...


@runtime_checkable
class OutputSink(Protocol):
    """Delivers the final prompt somewhere (clipboard, stdout, keyboard, ...)."""

    def deliver(self, text: str) -> None: ...
