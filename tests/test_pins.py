"""T-01.1.2: dependency versions are pinned exactly and the pin date is recorded."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def requirement_lines():
    # Non-empty, non-comment lines of requirements.txt
    text = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8")
    return [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]


def test_every_requirement_is_an_exact_pin():
    lines = requirement_lines()
    assert lines, "requirements.txt is empty"
    for line in lines:
        assert "==" in line, f"not an exact pin: {line}"


def test_pygame_ce_is_pinned():
    assert any(line.startswith("pygame-ce==") for line in requirement_lines())


def test_readme_records_pin_date():
    assert "Pinned on 2026-12-17" in (REPO_ROOT / "README.md").read_text(encoding="utf-8")
