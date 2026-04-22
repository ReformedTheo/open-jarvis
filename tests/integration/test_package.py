"""Package-level smoke: imports, protocol conformance, console entry point."""

from __future__ import annotations

from importlib.metadata import entry_points

from open_jarvis import (
    __version__,
    stages,  # noqa: F401 — triggers registration
)
from open_jarvis.protocols import (
    AudioSource,
    HotkeyListener,
    OutputSink,
    PromptRewriter,
    Transcriber,
)
from open_jarvis.registry import STAGES, available, build, default_key


def test_version_is_pep440ish() -> None:
    assert __version__.count(".") == 2
    parts = __version__.split(".")
    assert all(p.isdigit() for p in parts)


def test_every_stage_has_at_least_one_default_impl() -> None:
    for stage in STAGES:
        assert default_key(stage) is not None, f"stage {stage!r} has no default"
        assert default_key(stage) in available(stage)


def test_default_impls_all_satisfy_their_protocols() -> None:
    mapping = {
        "audio": AudioSource,
        "hotkey": HotkeyListener,
        "transcriber": Transcriber,
        "rewriter": PromptRewriter,
        "sink": OutputSink,
    }
    for stage, proto in mapping.items():
        impl = build(stage)
        assert isinstance(impl, proto), f"{stage}={impl!r} violates {proto.__name__}"


def test_console_script_entry_point_is_registered() -> None:
    """Wheel metadata must expose `open-jarvis` → `open_jarvis.app:run`."""
    scripts = entry_points(group="console_scripts")
    matching = [ep for ep in scripts if ep.name == "open-jarvis"]
    assert matching, "no `open-jarvis` console_scripts entry point found"
    assert matching[0].value == "open_jarvis.app:run"


def test_app_run_is_callable_without_executing() -> None:
    """Importing app.run must not block or start any listener at import time."""
    from open_jarvis.app import run

    assert callable(run)


def test_registry_module_keeps_the_five_canonical_stages() -> None:
    """Public contract: if you add a stage the whole ecosystem must adapt — lock it in."""
    assert STAGES == ("audio", "hotkey", "transcriber", "rewriter", "sink")
