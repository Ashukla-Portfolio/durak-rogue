"""Run every JSON rule case in tests/cases/ as its own named test (S-02.1)."""

import pytest

from tests.case_runner import load_cases, run_case
from tests.stub_adapter import stub_adapter

# The adapter that answers each case. E-01 uses the stub; E-02 swaps in the engine.
ADAPTER = stub_adapter

CASES = load_cases()


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_rule_case(case):
    result = run_case(case, ADAPTER)
    assert result.passed, f"expected {result.expected}, got {result.actual}"
