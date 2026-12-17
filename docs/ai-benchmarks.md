# AI benchmark results (T-10.5.1)

Command: `python tools/benchmark.py --games 1000` (seeds 0–999). Latest run: end of E-04, 2026-12-17.
Not part of the test suite. Re-run at the end of any epic that changes `durak_engine/` or `durak_ai/`.

The agent under test sits at a different seat each game (game number mod players);
every other seat is a random-legal agent. Thresholds are proposals (A-04).

| Check | Players | Games | Durak rate | Target | Result | Transfers | Reveals |
|---|---|---|---|---|---|---|---|
| T-10.1.2 four random agents (seats: 26.1%, 28.6%, 21.8%, 23.5%) | 4 | 1000 | max 28.6% | every seat 20%–30% | PASS | – | – |
| S-10.2 defence heuristic only | 4 | 1000 | 2.8% | < 20% | PASS | 311 | 59 |
| S-10.3 attack heuristic only | 4 | 1000 | 9.3% | < 20% | PASS | 306 | 98 |
| S-10.4 transfer heuristic only | 4 | 1000 | 18.6% | ≤ 25%, ≥ 1 transfer | PASS | 1328 | 470 |
| S-10.5 full heuristic | 2 | 1000 | 8.0% | < 30.0% | PASS | 1187 | 1642 |
| S-10.5 full heuristic | 4 | 1000 | 0.2% | < 15.0% | PASS | 745 | 613 |
| S-10.5 full heuristic | 8 | 1000 | 0.0% | < 7.5% | PASS | 680 | 755 |

Tuning passes used: 0 of 3 (every target met on the first run). Run time: about 42 s.

## History

| When | Change | Effect |
|---|---|---|
| End of E-03 | First run | All PASS (defence-only 4.9%; full 9.8% / 0.9% / 0.2% at 2 / 4 / 8 players) |
| End of E-04 | Defence plan skips unbeatable attacks above the cap (R-07) | Defence-only 4.9% -> 2.8%; full 8.0% / 0.2% / 0.0% |

## What the heuristic does

- **Opening:** leads the lowest non-trump rank; plays every card of that rank (up to the
  defender's cap) when it is 10 or lower, otherwise one card while the deck is not empty.
- **Pile-on:** adds cheap non-trump cards of ranks in play (any non-trump once the deck is
  empty), never more than the defender still has to face.
- **Transfer:** reveals a trump of the rank when it can (free; at most twice per card per
  turn), otherwise transfers with its cheapest non-trump card of the rank.
- **Defence:** matches each open attack with the cheapest card that beats it, hardest attacks
  first; takes if it cannot cover what the cap requires, or if covering would spend a
  trump of Queen or higher early in the game on a small pile.
