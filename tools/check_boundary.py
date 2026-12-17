"""Import-boundary check (T-01.2.1, gate G-2).

The pure-Python packages (the rules engine and anything else that must run
without a window) may never import pygame. This script parses every .py file
in those packages and reports each file that imports pygame.

Usage:  python tools/check_boundary.py      (exit code 0 = clean, 1 = violations)
"""

import ast
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Packages that must stay pygame-free. More are added as they are created.
PURE_PACKAGES = ("durak_engine", "durak_ai", "durak_run")

FORBIDDEN = "pygame"


def imports_forbidden(source: str) -> list[int]:
    """Return the line numbers in `source` that import the forbidden module."""
    lines = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            # Covers "import pygame", "import pygame.font", "import os, pygame as pg"
            if any(alias.name.split(".")[0] == FORBIDDEN for alias in node.names):
                lines.append(node.lineno)
        elif isinstance(node, ast.ImportFrom):
            # Covers "from pygame import x" and "from pygame.locals import *"
            if node.module and node.module.split(".")[0] == FORBIDDEN:
                lines.append(node.lineno)
    return lines


def find_violations(root: Path = REPO_ROOT, packages=PURE_PACKAGES) -> list[str]:
    """Return 'path:line' for every forbidden import under the given packages."""
    violations = []
    for package in packages:
        for path in sorted((root / package).rglob("*.py")):
            for line in imports_forbidden(path.read_text(encoding="utf-8")):
                violations.append(f"{path.relative_to(root).as_posix()}:{line}")
    return violations


def main() -> int:
    violations = find_violations()
    for v in violations:
        print(f"pygame import not allowed: {v}")
    print(f"{len(violations)} boundary violation(s)")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
