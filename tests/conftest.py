"""Pytest conftest: make the repo root importable (packages) and the
tests directory importable (case_runner)."""

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
for p in (str(ROOT), str(ROOT / "tests")):
    if p not in sys.path:
        sys.path.insert(0, p)