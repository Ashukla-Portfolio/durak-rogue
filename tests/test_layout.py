"""T-01.1.1: the repo has separate engine and UI packages."""

import importlib
from pathlib import Path

# Repo root = the folder above tests/
REPO_ROOT = Path(__file__).resolve().parent.parent
PACKAGES = ("durak_engine", "durak_ui")


def test_engine_and_ui_are_separate_packages():
    # Each package must be its own folder with an __init__.py
    for name in PACKAGES:
        assert (REPO_ROOT / name / "__init__.py").is_file(), f"{name}/__init__.py is missing"


def test_packages_import():
    # Importing each package must succeed
    for name in PACKAGES:
        assert importlib.import_module(name) is not None

# The "no pygame in the engine" check lives in tests/test_boundary.py (T-01.2.1).
