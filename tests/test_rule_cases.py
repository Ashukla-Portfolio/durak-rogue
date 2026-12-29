"""Parametrised run of every declarative rule case (S-02.1, T-02.1.2)."""

from __future__ import annotations

import pytest

from case_runner import load_case_files, run_case

_files = load_case_files()


@pytest.mark.parametrize("path,data", _files, ids=[p.stem for p, _ in _files])
def test_rule_case(path, data) -> None:
    for case in data["cases"]:
        try:
            run_case(case)
        except AssertionError as exc:
            raise AssertionError(f"{path.name}: case {case.get('name')!r}: {exc}") from exc