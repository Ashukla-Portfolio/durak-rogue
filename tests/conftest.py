"""Pytest conftest: make the repo root importable (packages) and the
tests directory importable (case_runner).

UI tests run with SDL's dummy drivers, so no screen or sound card is
needed; this must be set before pygame creates a window.
"""

import os
import pathlib
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = pathlib.Path(__file__).resolve().parent.parent
for p in (str(ROOT), str(ROOT / "tests")):
    if p not in sys.path:
        sys.path.insert(0, p)