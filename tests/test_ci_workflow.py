"""T-02.2.1: the CI workflow runs the suite on every push and pull request.

A real push is still needed to prove S-02.2 (a failing test turns CI red);
these checks only confirm the workflow file is set up to do that.
"""

from pathlib import Path

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "ci.yml"


def workflow_text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def test_triggers_on_push_and_pull_request():
    text = workflow_text()
    assert "\n  push:" in text
    assert "\n  pull_request:" in text


def test_runs_boundary_check_and_full_suite():
    text = workflow_text()
    assert "python tools/check_boundary.py" in text
    assert "run: python -m pytest\n" in text


def test_uses_pinned_requirements_and_python_version_file():
    text = workflow_text()
    assert "pip install -r requirements.txt" in text
    assert "python-version-file: .python-version" in text
