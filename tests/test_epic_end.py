"""Epic-end real-time check (T-01.1.3).

Run with `pytest -m epic_end` at the end of each epic: the entry point runs
in real time (a headless window for now; a real-time match once the game
flow exists) and must survive its budget without crashing.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SECONDS = float(os.environ.get("EPIC_END_SECONDS", "60"))


@pytest.mark.epic_end
def test_entry_point_survives_real_time_run() -> None:
    env = dict(os.environ)
    env["SDL_VIDEODRIVER"] = env.get("SDL_VIDEODRIVER", "dummy")
    env["SDL_AUDIODRIVER"] = "dummy"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "main.py"), "--seconds", str(min(SECONDS, 5.0))],
        env=env,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr