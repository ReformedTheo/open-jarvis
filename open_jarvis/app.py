"""Wire defaults from the registry, run the hotkey listener.

The daemon entry point. Keeps vendor imports out of pipeline.py — this is
the only module that knows which concrete impls exist.
"""

from __future__ import annotations

from . import stages  # noqa: F401 — side-effect: registers default impls
from .logging_setup import setup
from .pipeline import Pipeline
from .registry import build, default_key


def run() -> None:
    log = setup()
    log.info(
        "starting speech-to-prompt (audio=%s hotkey=%s transcriber=%s rewriter=%s sink=%s)",
        default_key("audio"),
        default_key("hotkey"),
        default_key("transcriber"),
        default_key("rewriter"),
        default_key("sink"),
    )

    pipeline = Pipeline(
        audio=build("audio"),
        transcriber=build("transcriber"),
        rewriter=build("rewriter"),
        sink=build("sink"),
    )
    hotkey = build("hotkey")
    hotkey.run(pipeline.on_press, pipeline.on_release)


if __name__ == "__main__":
    run()
