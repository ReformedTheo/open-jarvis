"""Pipeline orchestrator. Depends only on Protocols — no vendor imports.

Owns the recording state machine and the worker-thread handoff so the
hotkey listener never blocks on transcription / LLM work.
"""

from __future__ import annotations

import contextlib
import logging
import os
import threading

from .protocols import AudioSource, OutputSink, PromptRewriter, Transcriber

log = logging.getLogger("speech-to-prompt")


class Pipeline:
    def __init__(
        self,
        audio: AudioSource,
        transcriber: Transcriber,
        rewriter: PromptRewriter,
        sink: OutputSink,
    ) -> None:
        self.audio = audio
        self.transcriber = transcriber
        self.rewriter = rewriter
        self.sink = sink
        self._state_lock = threading.Lock()
        self._recording = False

    def on_press(self) -> None:
        with self._state_lock:
            if self._recording:
                return
            self._recording = True
        log.info("[hotkey] recording...")
        try:
            self.audio.start()
        except Exception as e:
            with self._state_lock:
                self._recording = False
            log.error("[audio] start failed: %s", e)

    def on_release(self) -> None:
        with self._state_lock:
            if not self._recording:
                return
            self._recording = False

        try:
            wav_path = self.audio.stop()
        except Exception as e:
            log.error("[audio] stop failed: %s", e)
            return

        if not wav_path:
            log.info("[hotkey] released (no audio captured)")
            return

        log.info("[hotkey] released, wav=%s", wav_path)
        threading.Thread(target=self._process, args=(wav_path,), daemon=True).start()

    def _process(self, wav_path: str) -> None:
        try:
            log.info("[pipeline] transcribing...")
            transcript = self.transcriber.transcribe(wav_path)
            if not transcript:
                log.info("[pipeline] empty transcript, skipping")
                return
            log.info(
                "[pipeline] transcript (%d chars): %s",
                len(transcript),
                transcript[:160],
            )

            log.info("[pipeline] rewriting...")
            final_prompt = self.rewriter.rewrite(transcript)

            self.sink.deliver(final_prompt)
            log.info("[pipeline] done, delivered %d chars", len(final_prompt))
        except Exception as e:
            log.error("[pipeline] failed: %s", e)
        finally:
            with contextlib.suppress(OSError):
                os.unlink(wav_path)
