"""S-01.2 / T-01.2.1: the engine/UI import boundary is enforced automatically."""

import shutil

from tools.check_boundary import REPO_ROOT, PURE_PACKAGES, find_violations, imports_forbidden


def test_clean_tree_reports_zero():
    # The real repo must have no pygame imports in the pure packages.
    assert find_violations() == []


def test_detects_every_import_form():
    # Each of these lines is a pygame import the checker must catch.
    for src in ("import pygame", "import pygame.font", "import os, pygame as pg",
                "from pygame import Rect", "from pygame.locals import *"):
        assert imports_forbidden(src) == [1], src
    # Look-alikes must not be flagged.
    assert imports_forbidden("import pygamex\nfrom mypygame import y") == []


def test_planted_import_fails_then_passes(tmp_path):
    # S-01.2: adding a deliberate pygame import makes the check fail,
    # removing it makes the check pass. Done on a copy so the repo is untouched.
    for package in PURE_PACKAGES:
        shutil.copytree(REPO_ROOT / package, tmp_path / package)
    planted = tmp_path / "durak_engine" / "planted.py"

    planted.write_text("import pygame\n", encoding="utf-8")
    assert find_violations(tmp_path) == ["durak_engine/planted.py:1"]

    planted.unlink()
    assert find_violations(tmp_path) == []
