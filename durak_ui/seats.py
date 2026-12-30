"""Seat configuration for quick play (T-14.1.1). Pure Python.

A configuration is one entry per seat: "human" or "ai". Quick play allows any
mix with at least one human; runs always use exactly one human (S-14.3,
which waits on E-05 on this branch).
"""

from dataclasses import dataclass, field

HUMAN, AI = "human", "ai"
MIN_SEATS, MAX_SEATS = 2, 8


@dataclass
class SeatConfig:
    kinds: list[str] = field(default_factory=list)

    @classmethod
    def one_human(cls, seats: int) -> "SeatConfig":
        """Preset: 1 human + the rest AI."""
        return cls([HUMAN] + [AI] * (seats - 1))

    @classmethod
    def all_human(cls, seats: int) -> "SeatConfig":
        """Preset: every seat human (pure hot-seat)."""
        return cls([HUMAN] * seats)

    @property
    def seats(self) -> int:
        return len(self.kinds)

    @property
    def humans(self) -> list[int]:
        return [s for s, kind in enumerate(self.kinds) if kind == HUMAN]

    def problem(self) -> str | None:
        """Why this setup cannot start, or None if it can."""
        if not MIN_SEATS <= self.seats <= MAX_SEATS:
            return f"Choose {MIN_SEATS} to {MAX_SEATS} seats."
        if not self.humans:
            return "At least one seat must be human."
        return None

    def labels(self) -> list[str]:
        """'You' for a single human, 'Player k' for several humans, 'AI k' for the rest."""
        labels, players, ais = [], 0, 0
        solo = len(self.humans) == 1
        for kind in self.kinds:
            if kind == HUMAN:
                players += 1
                labels.append("You" if solo else f"Player {players}")
            else:
                ais += 1
                labels.append(f"AI {ais}")
        return labels

    def toggle(self, seat: int) -> None:
        self.kinds[seat] = AI if self.kinds[seat] == HUMAN else HUMAN

    def resize(self, seats: int) -> None:
        """Grow (new seats are AI) or shrink, staying within 2-8."""
        seats = max(MIN_SEATS, min(MAX_SEATS, seats))
        self.kinds = (self.kinds + [AI] * seats)[:seats]