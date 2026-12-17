# durak-rogue

A roguelite built on the card game durak, made with pygame-ce.

## Requirements

- Python 3.15 (see `.python-version`)
- Exact package versions are pinned in `requirements.txt`.
  **Pinned on 2026-12-17:** pygame-ce 2.5.8, pytest 9.2.0, Python 3.15.

## Commands

Run each from the repo root, inside a fresh virtual environment
(`python3.15 -m venv .venv`, then activate it).

| What | Command |
|---|---|
| Install | `pip install -r requirements.txt` |
| Run the game | `python -m durak_ui` |
| Run the tests | `python -m pytest` |
| End-of-epic checks (real time, slow) | `python -m pytest -m epic_end` |
| Import-boundary check only | `python tools/check_boundary.py` |
| AI benchmarks, 1,000 games per check (not in the suite) | `python tools/benchmark.py` |
| Card contact sheet for review (T-12.1.2) | `python tools/contact_sheet.py` |
| Table screenshots at 2/4/6/8 players | `python tools/screenshots.py` |
| Random-game simulation gate (S-08.4) | `python tools/simulate.py` (default 10 games each at 2, 4, 8 players) |

## Layout

| Path | What lives there |
|---|---|
| `durak_engine/` | Rules engine. Pure Python; must never import pygame. |
| `durak_ai/` | Opponent agents, seat controllers, match runner, benchmark harness. Pure Python. |
| `durak_ui/` | pygame front end: window, rendering, input. |
| `docs/` | Design notes; `docs/rule-cases.md` defines the rule-case JSON format. |
| `tools/` | Developer commands (boundary check, simulations, benchmarks). |
| `tests/` | Automated tests (pytest). |
| `conftest.py` | Lets pytest import the packages from the repo root. |
