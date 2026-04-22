"""Wheel build smoke — produces a wheel with expected entry point."""

from __future__ import annotations

import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv not on PATH in this env")
def test_uv_build_produces_wheel_with_console_script(tmp_path: Path) -> None:
    out = tmp_path / "dist"
    result = subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", str(out)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert result.returncode == 0, f"uv build failed: {result.stderr}"

    wheels = list(out.glob("open_jarvis-*.whl"))
    assert wheels, "no wheel produced"
    wheel = wheels[0]

    with zipfile.ZipFile(wheel) as zf:
        names = zf.namelist()
        ep = next((n for n in names if n.endswith("entry_points.txt")), None)
        assert ep, "wheel has no entry_points.txt"
        content = zf.read(ep).decode()
        assert "[console_scripts]" in content
        assert "open-jarvis = open_jarvis.app:run" in content

        # package files must be present
        assert any(n == "open_jarvis/pipeline.py" for n in names)
        assert any(n == "open_jarvis/protocols.py" for n in names)
        assert any(n == "open_jarvis/registry.py" for n in names)
        assert any(n.startswith("open_jarvis/stages/") for n in names)
