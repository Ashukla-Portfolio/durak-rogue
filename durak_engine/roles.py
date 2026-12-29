"""Seat and role resolver (T-04.2.1), defence cap (T-04.3.1) and turn
rotation when players have emptied their hands (S-04.6: T-04.6.1, T-04.6.2).

Seats are 0-based and clockwise. Role resolution skips empty-handed
players (T-04.6.1) and measures seat distance over the players still
holding cards (T-04.6.2).

Rule choice (documented, S-04.2): after a turn the defender who still
holds cards leads next; otherwise the next holder clockwise of the
defender leads. The new defender is the next holder clockwise after the
new attacker.
"""

from __future__ import annotations

from .state import GameState


def clockwise(seat: int, n_players: int) -> int:
    return (seat + 1) % n_players


def holders(state: GameState) -> list[int]:
    """Seats still holding cards, in clockwise order starting at `seat`."""
    return [s for s in range(state.n_players) if state.hands[s]]


def next_holder_after(state: GameState, seat: int) -> int | None:
    """First seat clockwise after `seat` that still holds cards (T-04.6.2)."""
    for step in range(1, state.n_players):
        s = (seat + step) % state.n_players
        if state.hands[s]:
            return s
    return None


def seat_distance_over_holders(state: GameState, frm: int, to: int) -> int:
    """Clockwise distance from `frm` to `to` counting only players still
    holding cards (T-04.6.2); 0 when `frm` == `to`."""
    if frm == to:
        return 0
    order = holders(state)
    if frm not in order or to not in order:
        raise ValueError("seat_distance_over_holders: seats must hold cards")
    return order.index(to) - order.index(frm)


def eligible_throwins(state: GameState) -> list[int]:
    """Seats allowed to pile on this turn (S-05.4, S-05.5).

    The lead attacker may always add; so may the next three seats
    clockwise from the defender. The defender can never add (T-05.5.1).
    For a 5-player game with attacker 0 and defender 1 this is
    [0, 2, 3, 4] - the plan's N=5 example (T-05.6).
    """
    seats = {state.lead_attacker}
    for step in range(1, 4):
        seats.add((state.defender + step) % state.n_players)
    seats.discard(state.defender)
    # clockwise order starting from the attacker (T-05.6.1)
    ordered = []
    start = state.lead_attacker
    for step in range(state.n_players):
        s = (start + step) % state.n_players
        if s in seats:
            ordered.append(s)
    return ordered


def compute_cap(state: GameState) -> int:
    """Defence cap (T-04.3.1): the defender's hand size when the defence
    phase opens (recomputed after a transfer, T-07.4.1)."""
    return len(state.hands[state.defender])


def resolve_next_roles(state: GameState) -> None:
    """Rotate attacker and defender for the next turn (S-04.2, S-04.6).

    The defender who still holds cards leads next; otherwise the next
    holder clockwise leads. The new defender is the next holder after the
    new attacker. Callers must have checked the game is not over.
    """
    na = state.defender if state.hands[state.defender] else next_holder_after(state, state.defender)
    assert na is not None, "no holder left but game not over"
    nd = next_holder_after(state, na)
    if nd is None:
        # Only one holder remains; the game ends instead (checked by caller).
        nd = na
    state.attacker = na
    state.lead_attacker = na
    state.defender = nd