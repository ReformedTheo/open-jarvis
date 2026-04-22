"""AudioSource impl: sounddevice capture → int16 mono 16 kHz WAV.

Behavior identical to the original audio.AudioRecorder.
"""

from __future__ import annotations

import logging
import tempfile
import threading
import wave

import numpy as np
import sounddevice as sd

from ..registry import register

log = logging.getLogger("speech-to-prompt")


class SoundDeviceRecorder:
    def __init__(self, samplerate: int = 16000, channels: int = 1) -> None:
        self.samplerate = samplerate
        self.channels = channels
        self._frames: list[np.ndarray] = []
        self._stream: sd.InputStream | None = None
        self._lock = threading.Lock()

    def _callback(self, indata, frames, time_info, status) -> None:
        if status:
            log.warning("[audio] status: %s", status)
        self._frames.append(indata.copy())

    def start(self) -> None:
        with self._lock:
            if self._stream is not None:
                return
            self._frames = []
            self._stream = sd.InputStream(
                samplerate=self.samplerate,
                channels=self.channels,
                dtype="int16",
                callback=self._callback,
            )
            self._stream.start()

    def stop(self) -> str | None:
        with self._lock:
            if self._stream is None:
                return None
            try:
                self._stream.stop()
                self._stream.close()
            finally:
                self._stream = None
            frames = self._frames
            self._frames = []

        if not frames:
            return None

        audio = np.concatenate(frames, axis=0)
        if audio.size == 0:
            return None

        with tempfile.NamedTemporaryFile(prefix="stp_", suffix=".wav", delete=False) as tmp:
            path = tmp.name

        with wave.open(path, "wb") as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)
            wf.setframerate(self.samplerate)
            wf.writeframes(audio.tobytes())

        return path


register("audio", "sounddevice", lambda: SoundDeviceRecorder(), default=True)
