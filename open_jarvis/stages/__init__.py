"""Importing this package triggers registration of every default stage impl."""

from __future__ import annotations

from . import (  # noqa: F401
    audio_sounddevice,
    hotkey_pynput,
    rewrite_claude_cli,
    sink_clipboard,
    transcribe_mlx,
)
