"""Transcriber impl: mlx-whisper (Apple Silicon GPU)."""

from __future__ import annotations

import mlx_whisper

from ..registry import register

DEFAULT_MODEL_REPO = "mlx-community/whisper-base-mlx"


class MLXWhisperTranscriber:
    def __init__(self, model_repo: str = DEFAULT_MODEL_REPO, fp16: bool = True) -> None:
        self.model_repo = model_repo
        self.fp16 = fp16

    def transcribe(self, wav_path: str) -> str:
        result = mlx_whisper.transcribe(
            wav_path,
            path_or_hf_repo=self.model_repo,
            fp16=self.fp16,
        )
        return (result.get("text") or "").strip()


register("transcriber", "mlx-whisper", lambda: MLXWhisperTranscriber(), default=True)
