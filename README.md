# durak-rogue

A roguelite built on the card game durak, made with pygame-ce. Play an endless run of durak
games against AI opponents (1 to 7, growing as you survive). The run ends the first time you
are the durak, and your score is the number of games you survived. Quick play offers any
mix of human and AI seats (2–8), including pass-the-device hot-seat.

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
| Run the tests (about 1 minute; includes real-time UI checks) | `python -m pytest` |
| End-of-epic checks (real time, slow) | `python -m pytest -m epic_end` |
| Import-boundary check only | `python tools/check_boundary.py` |
| AI benchmarks, 1,000 games per check (not in the suite) | `python tools/benchmark.py` |
| Card contact sheet for review (T-12.1.2) | `python tools/contact_sheet.py` |
| Table screenshots at 2/4/6/8 players | `python tools/screenshots.py` |
| Random-game simulation gate (S-08.4) | `python tools/simulate.py` (default 10 games each at 2, 4, 8 players) |

## How to play

- **Main menu:** *Start run* (you against AI; one more opponent every 2 encounters), *Quick play*
  (choose seats), *Quit*.
- **Your move:** click cards to select them, then click the table to attack, add cards or pass the
  attack on; to defend, select one card and click the attack it beats. **Take**, **Reveal** and
  **Pass** buttons appear only when they are allowed. **Esc** pauses.
- A refused click shows why, above your hand.

## Layout

| Path | What lives there |
|---|---|
| `durak_engine/` | Rules engine: cards, deal, turn machine, legal actions, views, replay, simulation. Pure Python; never imports pygame. |
| `durak_ai/` | Opponent agents, seat controllers, match runner, benchmark harness. Pure Python. |
| `durak_run/` | Runs and encounters: opponent schedule, run state machine. Pure Python. |
| `durak_ui/` | pygame front end: menu, seat setup, game table, run screens, card art, layout. |
| `tools/` | Developer commands (boundary check, simulation, benchmarks, contact sheet, screenshots). |
| `tests/` | Automated tests (pytest); `tests/cases/*.json` are declarative rule cases. |
| `docs/` | `rule-cases.md` (case format), `ai-benchmarks.md`, `ticket-status.md`, `manual-test-checklist.md`. |
| `conftest.py` | Lets pytest import the packages from the repo root. |

## Testing approach

UI checks run without a display: tests inject real pygame events and read a per-frame draw log
of every card and key text the renderer drew. That is how hot-seat privacy, layout and input are
checked automatically. See `docs/manual-test-checklist.md` for what still needs a person.
