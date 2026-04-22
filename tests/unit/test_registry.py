"""registry.register / build / available / default_key."""

from __future__ import annotations

import pytest

from open_jarvis import registry


def _thing() -> str:
    return "thing"


def test_register_and_build_returns_factory_output(clean_registry) -> None:
    registry.register("audio", "fake", lambda: "AUDIO", default=True)
    assert registry.build("audio") == "AUDIO"
    assert registry.build("audio", "fake") == "AUDIO"


def test_default_key_tracks_last_default_registration() -> None:
    registry.register("sink", "a", lambda: "A", default=True)
    registry.register("sink", "b", lambda: "B", default=True)
    assert registry.default_key("sink") == "b"
    assert registry.build("sink") == "B"


def test_register_without_default_does_not_overwrite_default() -> None:
    registry.register("rewriter", "first", lambda: "FIRST", default=True)
    registry.register("rewriter", "second", lambda: "SECOND")
    assert registry.default_key("rewriter") == "first"
    assert registry.build("rewriter") == "FIRST"
    assert registry.build("rewriter", "second") == "SECOND"


def test_build_raises_when_no_default_registered(clean_registry) -> None:
    with pytest.raises(RuntimeError, match="no default registered"):
        registry.build("transcriber")


def test_build_raises_when_impl_missing() -> None:
    registry.register("transcriber", "real", lambda: "R", default=True)
    with pytest.raises(RuntimeError, match=r"no impl 'ghost'"):
        registry.build("transcriber", "ghost")


def test_register_rejects_unknown_stage() -> None:
    with pytest.raises(ValueError, match="unknown stage"):
        registry.register("bogus", "x", _thing)


def test_available_rejects_unknown_stage() -> None:
    with pytest.raises(ValueError, match="unknown stage"):
        registry.available("bogus")


def test_available_returns_copy_not_internal_dict() -> None:
    registry.register("hotkey", "x", _thing)
    snapshot = registry.available("hotkey")
    snapshot["other"] = _thing
    # original registry unaffected
    assert "other" not in registry.available("hotkey")


def test_factory_called_lazily_per_build() -> None:
    counter = {"n": 0}

    def factory() -> int:
        counter["n"] += 1
        return counter["n"]

    registry.register("audio", "counting", factory, default=True)
    assert registry.build("audio") == 1
    assert registry.build("audio") == 2
    assert counter["n"] == 2
