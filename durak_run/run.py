"""Run state machine (F-16).

    ACTIVE --start_encounter()--> encounter in progress
           --finish_encounter(player_was_durak=False)--> ACTIVE (score + 1)
           --finish_encounter(player_was_durak=True)---> ENDED

The ONLY way into ENDED is the player becoming durak (S-17.3); there is no
round limit, so a run is endless otherwise.
"""

import random
from dataclasses import dataclass, field

from durak_run.schedule import OPPONENT_SCHEDULE, Encounter, make_encounter, opponents_for

ACTIVE = "active"
ENDED = "ended"
PLAYER_SEAT = 0          # the human always sits in seat 0 in a run


class RunError(RuntimeError):
    """An action that the run's state does not allow (e.g. starting after it ended)."""


@dataclass
class EncounterRecord:
    number: int
    opponents: int
    seed: int
    player_was_durak: bool


@dataclass
class Run:
    seed: int
    schedule: tuple = OPPONENT_SCHEDULE
    state: str = ACTIVE
    score: int = 0                                   # encounters survived
    current: Encounter | None = None
    history: list[EncounterRecord] = field(default_factory=list)

    def __post_init__(self):
        self.rng = random.Random(self.seed)          # one seeded stream drives the whole run

    @property
    def encounters_started(self) -> int:
        return len(self.history) + (1 if self.current else 0)

    def start_encounter(self) -> Encounter:
        if self.state == ENDED:
            raise RunError("the run has ended; no further encounter can start")
        if self.current is not None:
            raise RunError("finish the current encounter first")
        number = len(self.history) + 1
        self.current = make_encounter(number, opponents_for(number, self.schedule),
                                      seed=self.rng.randrange(2 ** 31))
        return self.current

    def finish_encounter(self, player_was_durak: bool) -> None:
        if self.current is None:
            raise RunError("no encounter is in progress")
        enc = self.current
        self.history.append(EncounterRecord(enc.number, enc.opponents, enc.seed, player_was_durak))
        self.current = None
        if player_was_durak:
            self._end()
        else:
            self.score += 1

    def _end(self) -> None:
        self.state = ENDED                           # the single transition into ENDED

    def summary(self) -> dict:
        """What the run-end screen shows (S-16.3)."""
        final = self.history[-1] if self.history else None
        return {"seed": self.seed, "score": self.score,
                "final_opponents": final.opponents if final else 0,
                "final_encounter": final.number if final else 0}
