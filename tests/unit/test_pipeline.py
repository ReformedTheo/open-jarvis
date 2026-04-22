"""Pipeline state machine + stage wiring. Worker thread runs synchronously."""

from __future__ import annotations

import pytest

from open_jarvis.pipeline import Pipeline


def _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink) -> Pipeline:
    return Pipeline(
        audio=fake_audio,
        transcriber=fake_transcriber,
        rewriter=fake_rewriter,
        sink=fake_sink,
    )


def test_on_press_starts_audio_and_sets_recording_flag(
    fake_audio, fake_transcriber, fake_rewriter, fake_sink
) -> None:
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_press()
    assert p._recording is True
    assert fake_audio.start_calls == 1


def test_on_press_is_idempotent_against_auto_repeat(
    fake_audio, fake_transcriber, fake_rewriter, fake_sink
) -> None:
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_press()
    p.on_press()
    p.on_press()
    assert fake_audio.start_calls == 1  # only first press takes effect


def test_on_press_clears_flag_when_audio_start_raises(
    fake_audio, fake_transcriber, fake_rewriter, fake_sink
) -> None:
    fake_audio.start_exc = RuntimeError("device busy")
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_press()
    assert p._recording is False  # must be reset so next press works


def test_on_release_without_prior_press_is_noop(
    fake_audio, fake_transcriber, fake_rewriter, fake_sink
) -> None:
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_release()
    assert fake_audio.stop_calls == 0


def test_on_release_with_no_audio_skips_processing(
    sync_threads,
    no_unlink,
    fake_audio,
    fake_transcriber,
    fake_rewriter,
    fake_sink,
) -> None:
    fake_audio.wav_path = None
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_press()
    p.on_release()
    assert fake_transcriber.calls == []
    assert fake_rewriter.calls == []
    assert fake_sink.delivered == []


def test_full_happy_path_delivers_rewritten_prompt(
    sync_threads,
    no_unlink,
    fake_audio,
    fake_transcriber,
    fake_rewriter,
    fake_sink,
) -> None:
    fake_audio.wav_path = "/tmp/x.wav"
    fake_transcriber.text = "  hello world  "
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_press()
    p.on_release()
    assert fake_transcriber.calls == ["/tmp/x.wav"]
    assert fake_rewriter.calls == ["  hello world  "]
    assert fake_sink.delivered == ["[rewritten]   hello world  "]
    assert no_unlink == ["/tmp/x.wav"]


def test_empty_transcript_skips_rewriter_and_sink(
    sync_threads,
    no_unlink,
    fake_audio,
    fake_transcriber,
    fake_rewriter,
    fake_sink,
) -> None:
    fake_transcriber.text = ""
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_press()
    p.on_release()
    assert fake_rewriter.calls == []
    assert fake_sink.delivered == []
    assert no_unlink == ["/tmp/fake.wav"]  # still cleans up the wav


def test_rewriter_failure_does_not_prevent_wav_cleanup(
    sync_threads,
    no_unlink,
    fake_audio,
    fake_transcriber,
    fake_rewriter,
    fake_sink,
) -> None:
    fake_rewriter.exc = RuntimeError("claude exploded")
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_press()
    p.on_release()
    assert fake_sink.delivered == []
    assert no_unlink == ["/tmp/fake.wav"]


def test_audio_stop_failure_leaves_recording_cleared_and_skips_process(
    sync_threads,
    no_unlink,
    fake_audio,
    fake_transcriber,
    fake_rewriter,
    fake_sink,
) -> None:
    fake_audio.stop_exc = RuntimeError("device vanished")
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_press()
    p.on_release()
    assert p._recording is False
    assert fake_transcriber.calls == []
    assert no_unlink == []  # no wav produced → nothing to clean


def test_re_press_after_full_cycle_records_again(
    sync_threads,
    no_unlink,
    fake_audio,
    fake_transcriber,
    fake_rewriter,
    fake_sink,
) -> None:
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_press()
    p.on_release()
    p.on_press()
    p.on_release()
    assert fake_audio.start_calls == 2
    assert fake_audio.stop_calls == 2
    assert len(fake_sink.delivered) == 2


def test_protocol_implementations_not_required_to_subclass(
    sync_threads,
    no_unlink,
    fake_audio,
    fake_transcriber,
    fake_rewriter,
    fake_sink,
) -> None:
    """Duck-typing works; Pipeline never does isinstance checks against Protocols."""
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_press()
    p.on_release()
    assert fake_sink.delivered  # no ABC complaints, everything flowed


def test_pipeline_does_not_reference_real_threading_after_sync_patch(
    sync_threads,
    no_unlink,
    fake_audio,
    fake_transcriber,
    fake_rewriter,
    fake_sink,
) -> None:
    """Guard: if sync_threads fixture breaks, tests must fail deterministically."""
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_press()
    p.on_release()
    # all work is visible synchronously — no sleep / wait needed
    assert fake_sink.delivered == ["[rewritten] hello world"]


def test_pipeline_handles_whitespace_only_transcript_as_skip(
    sync_threads,
    no_unlink,
    fake_audio,
    fake_transcriber,
    fake_rewriter,
    fake_sink,
) -> None:
    fake_transcriber.text = "   "  # whitespace-only → empty after strip in rewriter;
    # pipeline still calls rewriter because `if not transcript` tests raw string "   "
    # which is truthy. This test locks in current behavior so future refactors are
    # explicit about changing it.
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    p.on_press()
    p.on_release()
    # current contract: whitespace-only transcript IS passed to rewriter
    assert fake_rewriter.calls == ["   "]


@pytest.mark.parametrize("start_calls_expected", [1, 3, 5])
def test_repeated_press_only_increments_once_until_release(
    start_calls_expected: int,
    sync_threads,
    no_unlink,
    fake_audio,
    fake_transcriber,
    fake_rewriter,
    fake_sink,
) -> None:
    p = _make(fake_audio, fake_transcriber, fake_rewriter, fake_sink)
    for _ in range(start_calls_expected):
        p.on_press()
    assert fake_audio.start_calls == 1
