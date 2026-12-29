"""Import-boundary check (T-01.2.1, S-01.2).

The engine (durak_engine) must never import the UI, the AI or the meta
game; durak_ai and durak_meta must never import the UI; only durak_ui may
import pygame. Every module of each package is parsed with ast and its
imports collected.
"""

from __future__ import annotations

import ast
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent

PACKAGE_IMPORTS = {
    "durak_engine": {"durak_ui", "durak_ai", "durak_meta"},
    "durak_ai": {"durak_ui", "durak_meta"},
    "durak_meta": {"durak_ui"},
}

UI_ONLY_MODULES = {"durak_ui", "pygame"}


def _imported_roots(tree: ast.AST) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                roots.add(node.module.split(".")[0])
    return roots


@pytest.mark.parametrize("package", sorted(PACKAGE_IMPORTS))
def test_package_has_no_forbidden_imports(package: str) -> None:
    forbidden = PACKAGE_IMPORTS[package]
    pkg_dir = ROOT / package
    assert pkg_dir.is_dir(), f"missing package {package}"
    offenders: list[str] = []
    for path in sorted(pkg_dir.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        found = _imported_roots(tree) & forbidden
        if found:
            offenders.append(f"{path.relative_to(ROOT)}: {sorted(found)}")
    assert not offenders, "forbidden imports:\n" + "\n".join(offenders)


@pytest.mark.parametrize("package", ["durak_engine", "durak_ai", "durak_meta"])
def test_only_ui_imports_pygame(package: str) -> None:
    pkg_dir = ROOT / package
    offenders: list[str] = []
    for path in sorted(pkg_dir.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        found = _imported_roots(tree) & {"pygame", "pygame_gui", "pygame_freetype"}
        if found:
            offenders.append(f"{path.relative_to(ROOT)}: {sorted(found)}")
    assert not offenders, "pygame outside durak_ui:\n" + "\n".join(offenders)


def test_main_may_import_anything() -> None:
    # The entry point wires the packages together; it is allowed to import them.
    tree = ast.parse((ROOT / "main.py").read_text(encoding="utf-8"))
    assert isinstance(tree, ast.Module)