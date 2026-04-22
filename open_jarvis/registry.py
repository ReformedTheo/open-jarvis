"""Stage registry. Maps string ids to factories; tracks per-stage default.

Each stage module self-registers on import. The pipeline selects impls by
stage name (and optionally a specific key); a future config loader can flip
selections without touching pipeline or stage code.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

Factory = Callable[[], Any]

STAGES = ("audio", "hotkey", "transcriber", "rewriter", "sink")

_registry: dict[str, dict[str, Factory]] = {s: {} for s in STAGES}
_defaults: dict[str, str] = {}


def register(stage: str, key: str, factory: Factory, *, default: bool = False) -> None:
    if stage not in _registry:
        raise ValueError(f"unknown stage {stage!r}; valid: {STAGES}")
    _registry[stage][key] = factory
    if default:
        _defaults[stage] = key


def build(stage: str, key: str | None = None) -> Any:
    chosen = key or _defaults.get(stage)
    if chosen is None:
        raise RuntimeError(f"no default registered for stage {stage!r}")
    factory = _registry[stage].get(chosen)
    if factory is None:
        available = sorted(_registry[stage].keys())
        raise RuntimeError(f"no impl {chosen!r} for stage {stage!r}; available: {available}")
    return factory()


def available(stage: str) -> dict[str, Factory]:
    if stage not in _registry:
        raise ValueError(f"unknown stage {stage!r}; valid: {STAGES}")
    return dict(_registry[stage])


def default_key(stage: str) -> str | None:
    return _defaults.get(stage)
