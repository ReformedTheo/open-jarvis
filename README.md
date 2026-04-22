# open-jarvis

> Hold a key. Speak. Get a clean, structured AI prompt on your clipboard.

A local, hotkey-triggered **speech-to-prompt** daemon for macOS (Apple Silicon). Push-to-talk transcription with [`mlx-whisper`](https://github.com/ml-explore/mlx-examples/tree/main/whisper), prompt polishing via the locally authenticated `claude` CLI, and clipboard delivery — all offline-friendly, no API keys, no cloud round-trip.

---

## What it does

1. You **hold Right Option** and speak.
2. You **release** — audio stops.
3. Whisper transcribes locally on the Apple Silicon GPU.
4. The `claude` CLI rewrites your rambling transcript into a clean, structured prompt.
5. The final prompt lands on your clipboard. Paste anywhere.

Ideal for:
- Dictating prompts to ChatGPT / Claude / Cursor / your own models without typing.
- Turning half-formed thoughts into well-organized asks.
- Anyone who thinks faster than they type.

---

## Architecture

```
  [ Right Option held ]
            │
            ▼
  ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐    ┌───────────┐
  │  pynput listener │───▶│  AudioRecorder   │───▶│  mlx-whisper     │───▶│  claude   │
  │    (main.py)     │    │   (audio.py)     │    │ (transcribe.py)  │    │   CLI     │
  └──────────────────┘    └──────────────────┘    └──────────────────┘    └─────┬─────┘
                                                                                │
                                                                                ▼
                                                                        ┌──────────────┐
                                                                        │  pyperclip   │
                                                                        │  (clipboard) │
                                                                        └──────────────┘
```

The `pynput` listener thread never blocks — transcription and Claude calls run on a daemon worker thread, so you can queue the next utterance as soon as you release the key.

---

## Requirements

- macOS on **Apple Silicon** (M1 / M2 / M3 / M4)
- Python 3.10+
- [`claude` CLI](https://docs.anthropic.com/claude/docs/claude-code) installed and authenticated (`claude login`)
- ~150 MB disk for the Whisper model (downloaded on first run)

---

## Quick start

```bash
git clone <this repo> open-jarvis && cd open-jarvis

uv venv --python 3.11 .venv
source .venv/bin/activate
uv pip install sounddevice numpy mlx-whisper pynput pyperclip

python main.py
```

If you don't have [`uv`](https://github.com/astral-sh/uv): `brew install uv` (or `curl -LsSf https://astral.sh/uv/install.sh | sh`). If `sounddevice` fails to build: `brew install portaudio` and retry.

On first launch macOS will prompt for three permissions. Grant all three to `.venv/bin/python`, then restart the script:

| Permission | Why |
|---|---|
| **Microphone** | Obvious. |
| **Accessibility** | `pynput` needs it to receive global key events. |
| **Input Monitoring** | Required alongside Accessibility for hotkey capture. |

System Settings → Privacy & Security → each section → toggle the python binary on.

Now hold **Right Option**, say something, release. Then ⌘V — your polished prompt is on the clipboard.

---

## Run as a background daemon

```bash
cp com.local.speechtoprompt.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$UID ~/Library/LaunchAgents/com.local.speechtoprompt.plist
launchctl enable     gui/$UID/com.local.speechtoprompt
```

It starts at login, restarts on crash, and logs to `~/Library/Logs/speech-to-prompt.{log,out.log,err.log}`.

Uninstall:

```bash
launchctl bootout gui/$UID/com.local.speechtoprompt
rm ~/Library/LaunchAgents/com.local.speechtoprompt.plist
```

---

## Configuration

| What | Where | How |
|---|---|---|
| **Hotkey** | `main.py` | Change `HOTKEY = keyboard.Key.alt_r`. Any single `pynput.keyboard.Key` works. (Chords require modifier-tracking — not supported out of the box.) |
| **Whisper model** | `transcribe.py` | Change `MODEL_REPO`. Any `mlx-community/whisper-*-mlx` repo: `whisper-base-mlx` (fast, default), `whisper-small-mlx`, `whisper-large-v3-mlx` (best, slowest). |
| **Prompt engineer instructions** | `analyze.py` | Edit `SYSTEM_PROMPT`. Keep the "output only the final prompt" rule — the pipeline copies stdout verbatim to the clipboard. |
| **Subprocess timeout** | `analyze.py` | `analyze(transcript, timeout=180)`. Bump for very long asks. |

---

## Files

```
open-jarvis/
├── main.py                         # Orchestrator: hotkey listener + pipeline worker
├── audio.py                        # sounddevice capture → int16 16 kHz WAV
├── transcribe.py                   # mlx-whisper wrapper
├── analyze.py                      # claude CLI subprocess + system prompt
├── com.local.speechtoprompt.plist  # launchd user agent
├── CLAUDE.md                       # Notes for Claude Code
└── .gitignore
```

---

## Troubleshooting

- **Nothing happens on hotkey.** Accessibility + Input Monitoring permissions missing or granted to the wrong binary. Re-grant to the exact path in `.venv/bin/python` and restart.
- **`claude` CLI not found on PATH.** When running via `launchd`, the plist sets `PATH` explicitly. If your `claude` lives somewhere other than `~/.claude/local` or `/opt/homebrew/bin`, edit the plist's `EnvironmentVariables` → `PATH`.
- **`claude CLI exited <n>`** in the log. Run `claude -p "test"` in a shell to see the real error (usually not authenticated, or over a usage limit).
- **First transcription is slow.** The Whisper model downloads on first use. Subsequent runs load from `~/.cache/huggingface/`.
- **Garbled audio / clipped words.** Check your default input device in System Settings → Sound. The recorder uses whatever macOS considers default.

---

## Privacy

Audio never leaves your machine. Transcription runs locally via MLX. The only network call is whatever the `claude` CLI itself makes — same as if you ran `claude -p` manually in a terminal.
