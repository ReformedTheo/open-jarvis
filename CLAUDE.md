# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# env (uv is the package manager; `brew install uv` if missing)
uv venv --python 3.11 .venv && source .venv/bin/activate
uv pip install sounddevice numpy mlx-whisper pynput pyperclip

# run (foreground; ctrl-C to stop)
python main.py

# install/remove launchd background daemon
cp com.local.speechtoprompt.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$UID ~/Library/LaunchAgents/com.local.speechtoprompt.plist
launchctl enable gui/$UID/com.local.speechtoprompt
launchctl bootout  gui/$UID/com.local.speechtoprompt   # uninstall

# tail logs
tail -f ~/Library/Logs/speech-to-prompt.log
tail -f ~/Library/Logs/speech-to-prompt.err.log
```

No test suite, no linter configured. If `sounddevice` install fails: `brew install portaudio`.

## Architecture

Push-to-talk voice-to-prompt pipeline. Single Python process, fully local — no cloud APIs.

**Data flow (triggered by holding `Right Option`):**

```
pynput listener (main.py)
  on_press  → AudioRecorder.start()          [audio.py]   sounddevice InputStream, int16 @ 16 kHz mono
  on_release → AudioRecorder.stop() → wav    → worker thread:
                  transcribe(wav)            [transcribe.py]  mlx_whisper + mlx-community/whisper-base-mlx
                  analyze(text)              [analyze.py]     subprocess → `claude -p <text> --append-system-prompt <SYSTEM_PROMPT>`
                  pyperclip.copy(result)                      final structured prompt lands on macOS clipboard
                  os.unlink(wav)                              temp wav cleanup in `finally`
```

**Concurrency model.** The `pynput` listener thread must never block — long-running work (Whisper + Claude CLI, seconds to minutes) runs on a daemon worker thread spawned from `on_release`. `AudioRecorder` serializes `start`/`stop` with a `threading.Lock` so duplicate hotkey events are no-ops; `SpeechToPrompt._state_lock` guards the `recording` flag around OS-generated key auto-repeat. The hotkey is a single key (`Key.alt_r`), not a chord — no modifier-tracking state machine.

**External dependencies the code assumes at runtime:**
- `claude` CLI authenticated (`claude login`) and on `$PATH`. The launchd plist sets `PATH` explicitly to `/Users/tlopes/.claude/local:…:/opt/homebrew/bin:…` because `launchd` does not inherit the login shell's env. If `claude` moves, update the plist.
- First run downloads the Whisper model (~145 MB) to the HuggingFace cache. No pre-fetch step.
- macOS permissions must be granted to the python binary (`.venv/bin/python`): **Microphone**, **Accessibility**, **Input Monitoring**. `pynput` silently fails to receive events without Accessibility/Input Monitoring.

**Prompt reformatting contract.** `analyze.SYSTEM_PROMPT` instructs Claude to preserve intent exactly, strip disfluencies, and emit only the final prompt text (no fences, no preamble). When changing it, keep the "output only final prompt" rule — downstream just copies stdout verbatim to the clipboard.

**Error handling boundary.** Pipeline errors log and drop the utterance; the daemon stays alive. `launchd` `KeepAlive=true` restarts the process only on crash, not on per-utterance failures.

## Changing the hotkey

Edit `HOTKEY` in `main.py`. For a chord (e.g. Option+Space) the listener needs modifier tracking — the current single-key press/release logic does not generalize.

## Changing the Whisper model

Edit `MODEL_REPO` in `transcribe.py`. Any `mlx-community/whisper-*-mlx` repo works; larger models trade latency for accuracy. No other code changes needed.
