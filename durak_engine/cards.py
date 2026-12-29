"""Card, suit and rank model (T-03.1.1, S-03.1).

Cards are frozen value objects: a Suit and a Rank. Ranks run 2..A; decks
for 5-8 players include the low cards 2..6 (durak_engine.deck).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


class Suit(IntEnum):
    CLUBS = 0
    DIAMONDS = 1
    HEARTS = 2
    SPADES = 3


class Rank(IntEnum):
    R2 = 2
    R3 = 3
    R4 = 4
    R5 = 5
    R6 = 6
    R7 = 7
    R8 = 8
    R9 = 9
    R10 = 10
    RJ = 11
    RQ = 12
    RK = 13
    RA = 14


_RANK_SHORT = {
    2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7", 8: "8", 9: "9",
    10: "10", 11: "J", 12: "Q", 13: "K", 14: "A",
}
_SUIT_CHAR = {Suit.CLUBS: "C", Suit.DIAMONDS: "D", Suit.HEARTS: "H", Suit.SPADES: "S"}
SUIT_UNICODE = {Suit.CLUBS: "\u2663", Suit.DIAMONDS: "\u2666", Suit.HEARTS: "\u2665", Suit.SPADES: "\u2660"}

ALL_SUITS = (Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS, Suit.SPADES)


@dataclass(frozen=True, slots=True)
class Card:
    suit: Suit
    rank: Rank

    @property
    def label(self) -> str:
        """Compact label, e.g. 'AS', '10H', '7C'."""
        return f"{_RANK_SHORT[int(self.rank)]}{_SUIT_CHAR[self.suit]}"

    def __str__(self) -> str:  # pragma: no cover - convenience only
        return self.label

    def is_trump(self, trump_suit: Suit | None) -> bool:
        return trump_suit is not None and self.suit == trump_suit

    @property
    def plain_sort_key(self) -> tuple[int, int]:
        """Lowest-first ordering of plain (non-trump) cards: rank then suit."""
        return (int(self.rank), int(self.suit))


def all_cards(low: Rank = Rank.R2) -> list[Card]:
    return [Card(s, r) for s in ALL_SUITS for r in Rank if r >= low]