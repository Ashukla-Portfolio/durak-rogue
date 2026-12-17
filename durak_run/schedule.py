"""Opponent schedule and encounter generation (F-17, R-15).

The schedule is plain data: entry k-1 is the opponent count for encounter k.
After the last entry the count stays at that value. R-15: start at 1, +1
every 2 encounters, stay at 7 from encounter 13 on.
"""

from dataclasses import dataclass

from durak_engine.cards import build_deck

MIN_OPPONENTS, MAX_OPPONENTS = 1, 7

OPPONENT_SCHEDULE = (1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7)


@dataclass(frozen=True)
class Encounter:
    number: int          # 1 for the first encounter of a run
    opponents: int       # AI seats, 1..7
    seed: int            # seed of the durak game

    @property
    def players(self) -> int:
        return self.opponents + 1                 # the player always has seat 0

    @property
    def deck_size(self) -> int:
        return len(build_deck(self.players))      # R-01: 24, 52 or 104


def opponents_for(number: int, schedule=OPPONENT_SCHEDULE) -> int:
    """Opponent count for encounter `number` (1-based), read from the schedule."""
    if number < 1:
        raise ValueError("encounters are numbered from 1")
    return schedule[min(number, len(schedule)) - 1]


def make_encounter(number: int, opponents: int, seed: int) -> Encounter:
    """An encounter with a bounded opponent count (T-17.1.1)."""
    if not MIN_OPPONENTS <= opponents <= MAX_OPPONENTS:
        raise ValueError(f"an encounter needs {MIN_OPPONENTS}-{MAX_OPPONENTS} opponents, got {opponents}")
    return Encounter(number, opponents, seed)
