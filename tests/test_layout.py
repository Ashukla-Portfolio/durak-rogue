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


def test_engine_has_no_pygame_imports():
    # AC of T-01.1.1: a search for pygame imports under the engine returns 0 matches.
    # (A simple line scan; T-01.2.1 replaces it with the full boundary checker.)
    hits = []
    for path in (REPO_ROOT / "durak_engine").rglob("*.py"):
        for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip().startswith(("import pygame", "from pygame")):
                hits.append(f"{path.relative_to(REPO_ROOT)}:{line_no}")
    assert hits == [], f"pygame imported in the engine: {hits}"
