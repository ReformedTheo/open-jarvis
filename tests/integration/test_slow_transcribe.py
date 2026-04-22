"""Opt-in slow test: real mlx-whisper on a synthetic silent WAV.

Run with `pytest -m slow`. Skipped by default because the first run downloads
the whisper model (~145 MB) to the HuggingFace cache.
"""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
import pytest


@pytest.mark.slow
def test_mlx_transcriber_returns_string_on_silent_wav(tmp_path: Path) -> None:
    from open_jarvis.stages.transcribe_mlx import MLXWhisperTranscriber

    # 0.5 s of silence at 16 kHz mono int16
    samples = np.zeros(8000, dtype=np.int16)
    path = tmp_path / "silent.wav"
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(samples.tobytes())

    result = MLXWhisperTranscriber().transcribe(str(path))
    assert isinstance(result, str)
    # silence should transcribe to empty-ish; contract is just "returns a string"


@pytest.mark.slow
def test_mlx_transcriber_accepts_custom_model_repo() -> None:
    from open_jarvis.stages.transcribe_mlx import DEFAULT_MODEL_REPO, MLXWhisperTranscriber

    t = MLXWhisperTranscriber(model_repo=DEFAULT_MODEL_REPO, fp16=True)
    assert t.model_repo == DEFAULT_MODEL_REPO
    assert t.fp16 is True
