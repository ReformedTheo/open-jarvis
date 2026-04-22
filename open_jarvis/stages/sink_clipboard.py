"""OutputSink impl: macOS clipboard via pyperclip."""

from __future__ import annotations

import pyperclip

from ..registry import register


class ClipboardSink:
    def deliver(self, text: str) -> None:
        pyperclip.copy(text)


register("sink", "clipboard", lambda: ClipboardSink(), default=True)
