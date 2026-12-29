# Test harness (T-02.1.1)

**Framework:** pytest (already pinned in `requirements.txt` and `shell.nix`).

**Rule-case format:** JSON files under `tests/cases/`. Each file describes
one or more *rule cases*: a declarative setup (seats, seed, hands, deck
order, trump) followed by expected engine behaviour (legal actions,
resulting state hashes, rejected actions). The runner is
`tests/case_runner.py`; `tests/test_rule_cases.py` parametrises pytest over
every case file, so a new rule case is a new JSON file with no Python.

Case schema (v1):

```json
{
  "cases": [
    {
      "name": "deck has 36 cards for 2 players",
      "kind": "deck",
      "players": 2,
      "seed": 1,
      "expect_count": 36
    }
  ]
}
```

`kind` selects a checker registered in `case_runner.CHECKS`; checkers are
added as the engine grows (E-02 onward).