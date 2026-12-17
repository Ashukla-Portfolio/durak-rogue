"""T-02.1.2: the case runner itself (named results, isolated failures, format errors)."""

import json

import pytest

from tests.case_runner import CASES_DIR, CaseFormatError, load_cases, run_cases
from tests.stub_adapter import stub_adapter


def test_fifty_sample_cases_give_fifty_named_results():
    cases = load_cases([CASES_DIR / "defence.json"])
    results = run_cases(cases, stub_adapter)
    assert len(results) == 50
    assert len({r.name for r in results}) == 50      # every result is named, uniquely
    assert all(r.passed for r in results)


def test_one_wrong_expectation_fails_exactly_that_case():
    cases = load_cases([CASES_DIR / "defence.json"])
    wrong = cases[7]["name"]
    cases[7] = dict(cases[7], expect="DELIBERATELY_WRONG")
    failed = [r.name for r in run_cases(cases, stub_adapter) if not r.passed]
    assert failed == [wrong]


def write_cases(tmp_path, cases):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"description": "t", "cases": cases}), encoding="utf-8")
    return path


def test_missing_field_is_reported(tmp_path):
    path = write_cases(tmp_path, [{"name": "x", "players": 2}])
    with pytest.raises(CaseFormatError, match="missing"):
        load_cases([path])


def test_duplicate_names_are_reported(tmp_path):
    case = {"name": "same", "players": 2, "trump": "H", "hands": [[], []],
            "action": {"type": "take", "seat": 1}, "expect": "accepted"}
    path = write_cases(tmp_path, [case, case])
    with pytest.raises(CaseFormatError, match="duplicate"):
        load_cases([path])


def test_adapter_crash_is_a_failure_not_a_crash():
    def broken_adapter(case):
        raise RuntimeError("boom")
    case = load_cases([CASES_DIR / "defence.json"])[0]
    result = run_cases([case], broken_adapter)[0]
    assert not result.passed and "RuntimeError" in result.actual
