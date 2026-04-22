"""Process-wide logger configuration. Behavior preserved from prior main.py."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_DIR = Path.home() / "Library" / "Logs"
LOG_FILE = LOG_DIR / "speech-to-prompt.log"

_configured = False


def setup() -> logging.Logger:
    global _configured
    logger = logging.getLogger("speech-to-prompt")
    if _configured:
        return logger

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")

    stream = logging.StreamHandler(sys.stdout)
    stream.setFormatter(fmt)
    logger.addHandler(stream)

    rot = RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=3)
    rot.setFormatter(fmt)
    logger.addHandler(rot)

    logger.propagate = False
    _configured = True
    return logger
