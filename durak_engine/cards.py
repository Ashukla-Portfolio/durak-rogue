"""Cards, decks and shuffling (R-01, R-08; F-03).

A card is (rank, suit, copy). Ranks are numbers 2..14 (J=11, Q=12, K=13,
A=14). `copy` is 1 or 2: two-deck games (5-8 players) hold two copies of
every card, which the engine must tell apart even though they are equal in
strength.
"""

import random
from typing import NamedTuple

SUITS = ("S", "H", "D", "C")                     # spades, hearts, diamonds, clubs
SUIT_SYMBOLS = {"S": "♠", "H": "♥", "D": "♦", "C": "♣"}
RANK_NAMES = {2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7", 8: "8", 9: "9",
              10: "10", 11: "J", 12: "Q", 13: "K", 14: "A"}
RANK_VALUES = {name: value for value, name in RANK_NAMES.items()}

MIN_PLAYERS, MAX_PLAYERS = 2, 8


class Card(NamedTuple):
    rank: int       # 2..14
    suit: str       # one of SUITS
    copy: int = 1   # 1, or 2 for the second deck in 5-8 player games

    def __str__(self) -> str:
        text = f"{RANK_NAMES[self.rank]}{self.suit}"
        return text if self.copy == 1 else f"{text}#{self.copy}"

    def label(self) -> str:
        """Human-readable form with a suit symbol, e.g. '10♥'."""
        return f"{RANK_NAMES[self.rank]}{SUIT_SYMBOLS[self.suit]}"


def parse_card(text: str) -> Card:
    """'10H' -> Card(10, 'H'); '7S#2' -> Card(7, 'S', 2)."""
    body, _, copy = text.partition("#")
    rank, suit = body[:-1], body[-1]
    if rank not in RANK_VALUES or suit not in SUITS:
        raise ValueError(f"not a card: {text!r}")
    return Card(RANK_VALUES[rank], suit, int(copy) if copy else 1)


def deck_ranks(players: int) -> range:
    """Ranks used for a player count: 9..A for 2 players, 2..A otherwise."""
    return range(9, 15) if players == 2 else range(2, 15)


def deck_copies(players: int) -> int:
    """How many 52-card decks are combined: 2 for 5-8 players, else 1."""
    return 2 if players >= 5 else 1


def build_deck(players: int) -> list[Card]:
    """Unshuffled deck for a player count (R-01): 24, 52 or 104 cards."""
    if not MIN_PLAYERS <= players <= MAX_PLAYERS:
        raise ValueError(f"player count must be {MIN_PLAYERS}-{MAX_PLAYERS}, got {players}")
    return [Card(rank, suit, copy)
            for copy in range(1, deck_copies(players) + 1)
            for suit in SUITS
            for rank in deck_ranks(players)]


def shuffled(cards: list[Card], rng: random.Random) -> list[Card]:
    """Return a shuffled copy; the same rng seed always gives the same order."""
    out = list(cards)
    rng.shuffle(out)
    return out


def beats(defence: Card, attack: Card, trump: str) -> bool:
    """True if `defence` beats `attack` (R-08).

    Same suit needs a strictly higher rank, so equal ranks (including the two
    identical copies in a two-deck game) never beat. A trump beats any
    non-trump; trump against trump needs a higher trump.
    """
    if defence.suit == attack.suit:
        return defence.rank > attack.rank
    return defence.suit == trump


def sort_key(card: Card, trump: str) -> tuple:
    """Sort hands by trump-last, then suit, then rank (for display and AI)."""
    return (card.suit == trump, SUITS.index(card.suit), card.rank, card.copy)
