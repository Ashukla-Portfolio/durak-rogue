"""What a seat has been shown (S-31.1, T-31.1.1, F-31).

The state keeps, for each seat, the cards of other hands it has been
shown: knowledge[seat] maps card -> current owner. A known card stops
being known when it is played or discarded, and it follows its card when
the card changes hands in front of the knower (sync_knowledge).

Seat views (durak_engine.views) carry exactly these cards and nothing
else of hidden hands (T-31.1.1, leak test T-08.3.2).
"""

from __future__ import annotations

from .cards import Card
from .state import GameState


def init_knowledge(state: GameState) -> None:
    state.knowledge = [dict() for _ in range(state.n_players)]


def show(state: GameState, knower: int, card: Card, owner: int) -> bool:
    """Record that `knower` has been shown `card`, currently held by `owner`.

    Only meaningful while the card is in the owner's hand; sync_knowledge
    drops it otherwise. Returns True when the knowledge was recorded.
    """
    if knower == owner:
        return False
    if card not in state.hands[owner]:
        return False
    state.knowledge[knower][card] = owner
    return True


def show_hand(state: GameState, knower: int, owner: int) -> None:
    """Show the whole hand of `owner` to `knower` (Open Book, X-Ray Specs)."""
    for card in state.hands[owner]:
        show(state, knower, card, owner)


def show_trumps_in(state: GameState, knower: int, owner: int) -> None:
    """Show every trump currently held by `owner` (Trump Sniffer)."""
    if state.trump_suit is None:
        return
    for card in state.hands[owner]:
        if card.is_trump(state.trump_suit):
            show(state, knower, card, owner)


def lowest_card(state: GameState, seat: int) -> Card | None:
    """The seat's lowest card: plain cards before trumps, lowest rank
    first (design doc section 2, used by the swap items)."""
    hand = state.hands[seat]
    if not hand:
        return None
    trump = state.trump_suit
    return min(hand, key=lambda c: (c.is_trump(trump), c.plain_sort_key))


def sync_knowledge(state: GameState) -> None:
    """Re-point known cards at their current owner and forget the ones
    that left every hand (played, discarded or revealed)."""
    owner_of: dict[Card, int] = {}
    for seat, hand in enumerate(state.hands):
        for card in hand:
            owner_of[card] = seat
    for knower in range(state.n_players):
        known = state.knowledge[knower]
        for card in list(known):
            owner = owner_of.get(card)
            if owner is None:
                del known[card]
            else:
                known[card] = owner


def known_cards(state: GameState, seat: int) -> dict[Card, int]:
    """Copy of what `seat` has been shown: {card: owner}."""
    return dict(state.knowledge[seat])