"""Defence comparators, pairing and take/success resolution (F-06).

Same-suit defence (S-06.1, T-06.1.1): a card beats an attack of the same
suit when its rank is higher. Trump defence (S-06.2, T-06.2.1): **any**
trump beats **any** non-trump card, whatever the rank. Pairing (S-06.3,
T-06.3.1) lives on the state's pairs list.
"""

from __future__ import annotations

from .cards import Card, Suit
from .state import GameState, Pair


def can_beat(attack: Card, defence: Card, trump_suit: Suit | None) -> bool:
    """True when `defence` legally beats `attack` (T-06.1.1, T-06.2.1).

    Any trump beats any non-trump card. Trump beats trump by rank. A plain
    card never beats a trump, and plain cards of different suits never beat
    each other.
    """
    attack_trump = attack.is_trump(trump_suit)
    defence_trump = defence.is_trump(trump_suit)
    if defence_trump and not attack_trump:
        return True  # any trump beats any plain card, whatever the rank
    if defence_trump == attack_trump and defence.suit == attack.suit:
        return defence.rank > attack.rank
    return False


def undefended_targets(state: GameState) -> list[int]:
    """Indices of pairs whose attack has no defence yet (T-06.4.1)."""
    return [i for i, p in enumerate(state.pairs) if p.defence is None]


def all_defended(state: GameState) -> bool:
    return all(p.defence is not None for p in state.pairs)


def take_all(state: GameState, seat: int) -> int:
    """The defender takes every card on the table, beaten or not
    (T-06.5.1). Returns the number of cards taken."""
    count = 0
    for pair in state.pairs:
        state.hands[seat].append(pair.attack.card)
        count += 1
        if pair.defence is not None:
            state.hands[seat].append(pair.defence)
            count += 1
    state.pairs = []
    return count


def discard_beaten(state: GameState) -> int:
    """Success resolution: every beaten pair goes to the discard (S-06.6).
    Undefended excess cards are returned to the seat that played them
    (T-06.6.2, T-06.7.1) before the draw queue is built (T-06.7.2)."""
    returned = 0
    for pair in state.pairs:
        if pair.defence is not None:
            state.discard.append(pair.attack.card)
            state.discard.append(pair.defence)
        else:
            state.hands[pair.attack.seat].append(pair.attack.card)
            returned += 1
    state.pairs = []
    return returned


def pairing_table(state: GameState) -> list[tuple[Card, int, Card | None, int | None]]:
    """(attack card, attack seat, defence card, defender seat) per pair -
    the pairing table on the game state (T-06.3.1) and the played_by
    tracking of T-06.6.1."""
    return [(p.attack.card, p.attack.seat, p.defence, p.defender) for p in state.pairs]