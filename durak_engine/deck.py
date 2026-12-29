"""Deck builder by player count (T-03.1.2) and seeded shuffle (T-03.1.3).

Deck composition (S-03.1): 2-4 players play with the 36-card deck
(6..A); 5-8 players play with the 52-card deck (2..A), so the bigger
table gets the low cards too.
"""

from __future__ import annotations

import random

from .cards import ALL_SUITS, Card, Rank

MIN_PLAYERS = 2
MAX_PLAYERS = 8


def build_deck(players: int) -> list[Card]:
    if not MIN_PLAYERS <= players <= MAX_PLAYERS:
        raise ValueError(f"players must be {MIN_PLAYERS}..{MAX_PLAYERS}, got {players}")
    low = Rank.R6 if players <= 4 else Rank.R2
    return [Card(suit, rank) for suit in ALL_SUITS for rank in Rank if rank >= low]


def deck_size(players: int) -> int:
    return len(build_deck(players))


def seeded_shuffle(cards: list[Card], seed: object) -> list[Card]:
    """Deterministic shuffle: an int (or any hashable) seed, or a Random."""
    rng = seed if isinstance(seed, random.Random) else random.Random(f"shuffle:{seed!r}")
    out = list(cards)
    rng.shuffle(out)
    return out