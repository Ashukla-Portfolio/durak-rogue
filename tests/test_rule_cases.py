"""Run every JSON rule case in tests/cases/ as its own named test (S-02.1)."""

import pytest

from tests.case_runner import load_cases, run_case
from tests.engine_adapter import engine_adapter

# The adapter that answers each case: the real rules engine (the E-01 stub is retired).
ADAPTER = engine_adapter

CASES = load_cases()


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_rule_case(case):
    result = run_case(case, ADAPTER)
    assert result.passed, f"expected {result.expected}, got {result.actual}"
