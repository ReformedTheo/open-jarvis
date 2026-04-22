"""HotkeyListener impl: pynput global key listener.

Single-key press/release (no chords). Ignores auto-repeat via the Pipeline's
own state machine, so this listener just forwards every event.
"""

from __future__ import annotations

from pynput import keyboard

from ..registry import register

DEFAULT_HOTKEY = keyboard.Key.alt_r


class PynputHotkey:
    def __init__(self, hotkey: keyboard.Key = DEFAULT_HOTKEY) -> None:
        self.hotkey = hotkey

    def run(self, on_press, on_release) -> None:
        key = self.hotkey

        def _press(k):
            if k == key:
                on_press()

        def _release(k):
            if k == key:
                on_release()

        with keyboard.Listener(on_press=_press, on_release=_release) as listener:
            listener.join()


register("hotkey", "pynput", lambda: PynputHotkey(), default=True)
