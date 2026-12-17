"""Per-seat information view (S-08.3, T-07.3.2).

A SeatView holds only what that seat is allowed to know: its own hand, the
other players' hand SIZES, the table, trump, counts of deck and discard, and
any trump revealed this turn. It has no field for other hands or deck order,
so code that only receives views (AI agents, the UI) cannot peek.
"""

from dataclasses import dataclass

from durak_engine.cards import Card
from durak_engine.state import GameState


@dataclass(frozen=True)
class SeatView:
    seat: int
    players: int
    hand: tuple[Card, ...]
    hand_sizes: tuple[int, ...]                       # every seat's card count
    table: tuple[tuple[Card, int, Card | None], ...]  # (attack, played by, defence)
    trump: str
    trump_card: Card | None                           # the face-up bottom card, while still in the deck
    deck_count: int
    discard_count: int
    revealed: tuple[tuple[int, Card], ...]            # (seat, trump) shown this turn
    attacker: int
    defender: int
    phase: str
    to_act: int | None
    cap: int
    defences: int
    turn: int
    durak: int | None
    last_result: dict | None


def view_for(state: GameState, seat: int) -> SeatView:
    return SeatView(
        seat=seat,
        players=state.players,
        hand=tuple(state.hands[seat]),
        hand_sizes=tuple(len(h) for h in state.hands),
        table=tuple((p.attack, p.by, p.defence) for p in state.table),
        trump=state.trump,
        trump_card=state.deck[0] if state.deck else None,
        deck_count=len(state.deck),
        discard_count=len(state.discard),
        revealed=tuple(state.revealed),
        attacker=state.attacker, defender=state.defender, phase=state.phase,
        to_act=state.to_act, cap=state.cap, defences=state.defences,
        turn=state.turn, durak=state.durak, last_result=_own_returns_only(state.last_result, seat),
    )


def _own_returns_only(result: dict | None, seat: int) -> dict | None:
    """Cards returned to OTHER players are now hidden in their hands, so the view
    keeps only who got a card back (card shown as None), not which card."""
    if result is None:
        return None
    returned = [[owner, card if owner == seat else None] for owner, card in result["returned"]]
    return {**result, "returned": returned}


def view_to_dict(view: SeatView) -> dict:
    """JSON-ready form (used by the leak test and for debugging)."""
    card = lambda c: str(c) if c else None
    return {
        "seat": view.seat, "players": view.players,
        "hand": [str(c) for c in view.hand], "hand_sizes": list(view.hand_sizes),
        "table": [[str(a), by, card(d)] for a, by, d in view.table],
        "trump": view.trump, "trump_card": card(view.trump_card),
        "deck_count": view.deck_count, "discard_count": view.discard_count,
        "revealed": [[s, str(c)] for s, c in view.revealed],
        "attacker": view.attacker, "defender": view.defender, "phase": view.phase,
        "to_act": view.to_act, "cap": view.cap, "defences": view.defences,
        "turn": view.turn, "durak": view.durak, "last_result": view.last_result,
    }
