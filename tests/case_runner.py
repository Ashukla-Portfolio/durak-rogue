"""Declarative rule-case runner (S-02.1, T-02.1.2).

Loads JSON case files (format: docs/rule-cases.md), hands each case to an
adapter, and reports a named pass/fail result per case. The adapter is any
function `adapter(case) -> str` returning "accepted" or a reason code.
"""

import json
from dataclasses import dataclass
from pathlib import Path

CASES_DIR = Path(__file__).resolve().parent / "cases"
REQUIRED_FIELDS = ("name", "players", "trump", "hands", "action", "expect")


class CaseFormatError(ValueError):
    """A case file is malformed (missing field, duplicate name, bad JSON)."""


@dataclass
class CaseResult:
    name: str
    passed: bool
    expected: str
    actual: str


def load_cases(paths=None) -> list[dict]:
    """Read every case from the given files (default: tests/cases/*.json)."""
    paths = sorted(CASES_DIR.glob("*.json")) if paths is None else paths
    cases, seen = [], set()
    for path in paths:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except json.JSONDecodeError as err:
            raise CaseFormatError(f"{path}: invalid JSON ({err})") from err
        for case in data["cases"]:
            missing = [f for f in REQUIRED_FIELDS if f not in case]
            if missing:
                raise CaseFormatError(f"{path}: case {case.get('name', '?')} is missing {missing}")
            if case["name"] in seen:
                raise CaseFormatError(f"{path}: duplicate case name {case['name']}")
            seen.add(case["name"])
            cases.append(case)
    return cases


def run_case(case: dict, adapter) -> CaseResult:
    """Run one case; any exception inside the adapter counts as a failure."""
    try:
        actual = adapter(case)
    except Exception as err:  # report, don't crash the whole run
        actual = f"ERROR: {type(err).__name__}: {err}"
    return CaseResult(case["name"], actual == case["expect"], case["expect"], actual)


def run_cases(cases: list[dict], adapter) -> list[CaseResult]:
    """Run every case and return one named result per case, in order."""
    return [run_case(case, adapter) for case in cases]
