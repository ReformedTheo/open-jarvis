"""PromptRewriter impl: locally authenticated `claude` CLI.

System prompt preserved verbatim from the original analyze.py — downstream
sinks copy the stdout directly, so the "output only final prompt" rule is
load-bearing.
"""

from __future__ import annotations

import shutil
import subprocess

from ..registry import register

SYSTEM_PROMPT = """You are a prompt engineer. Convert the raw voice transcript below into a single, clean, highly structured, professional prompt for an AI assistant.

Rules:
- Preserve the user's intent exactly. Do not add new requirements or assumptions.
- Remove filler words, false starts, hesitations, and repetitions.
- Organize into clear sections (Goal, Context, Requirements, Constraints, Output Format) when the content warrants it.
- Use imperative voice and precise technical vocabulary.
- Output ONLY the final prompt text. No preamble, no explanations, no markdown code fences, no commentary."""

DEFAULT_TIMEOUT = 180


class ClaudeCLIRewriter:
    def __init__(
        self,
        system_prompt: str = SYSTEM_PROMPT,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        self.system_prompt = system_prompt
        self.timeout = timeout

    def rewrite(self, transcript: str) -> str:
        transcript = transcript.strip()
        if not transcript:
            return ""

        if shutil.which("claude") is None:
            raise RuntimeError("`claude` CLI not found on PATH")

        try:
            result = subprocess.run(
                [
                    "claude",
                    "-p",
                    transcript,
                    "--append-system-prompt",
                    self.system_prompt,
                ],
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as e:
            raise RuntimeError(f"claude CLI timed out after {self.timeout}s") from e

        if result.returncode != 0:
            err = (result.stderr or "").strip() or "unknown error"
            raise RuntimeError(f"claude CLI exited {result.returncode}: {err}")

        out = (result.stdout or "").strip()
        if not out:
            raise RuntimeError("claude CLI returned empty output")
        return out


register("rewriter", "claude-cli", lambda: ClaudeCLIRewriter(), default=True)
