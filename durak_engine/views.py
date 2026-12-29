"""Per-player information view (S-08.3, T-08.3.1).

A view carries: the seat's own hand, public information (deck count,
trump, table with pairing and played_by, discard count, revealed
trumps, cap, roles, phase, ranks in play, finish state) and exactly the
cards the seat has been shown (S-31.1) - nothing else of hidden hands.
The leak test (T-08.3.2) enforces that.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .actions import Action
from .cards import Card, Suit
from .state import GameState


@dataclass
class PlayerView:
    seat: int
    hand: list[Card]
    deck_count: int
    trump_suit: Suit | None
    trump_card: Card | None
    pairs: list[tuple[Card, int, Card | None, int | None]]
    discard_count: int
    revealed: list[tuple[Card, int]]
    cap: int
    phase: str
    attacker: int
    lead_attacker: int
    defender: int
    ranks_in_play: set[int]
    known: dict[int, list[Card]]  # owner seat -> shown cards (S-31.1)
    hand_sizes: list[int] = field(default_factory=list)  # public card counts
    legal: list[Action] = field(default_factory=list)
    out_order: list[int] = field(default_factory=list)
    finished: bool = False
    durak: int | None = None
    finishing_order: list[int] = field(default_factory=list)


def view_for(game, seat: int) -> PlayerView:
    """Project the game state onto what `seat` may know (T-08.3.1)."""
    st: GameState = game.state
    known: dict[int, list[Card]] = {}
    for card, owner in st.knowledge[seat].items():
        known.setdefault(owner, []).append(card)
    legal = game.legal_actions() if game.decision_seat() == seat else []
    from .defence import pairing_table

    return PlayerView(
        seat=seat,
        hand=list(st.hands[seat]),
        deck_count=len(st.deck),
        trump_suit=st.trump_suit,
        trump_card=st.trump_card,
        pairs=pairing_table(st),
        discard_count=len(st.discard),
        revealed=list(st.revealed),
        cap=st.cap,
        phase=st.phase,
        attacker=st.attacker,
        lead_attacker=st.lead_attacker,
        defender=st.defender,
        ranks_in_play=set(st.ranks_in_play),
        known=known,
        legal=legal,
        hand_sizes=[len(h) for h in st.hands],
        out_order=list(st.out_order),
        finished=st.finished,
        durak=st.durak,
        finishing_order=list(st.finishing_order),
    )


def public_cards(view: PlayerView) -> set[Card]:
    """Every card object a view may legitimately contain (leak test)."""
    allowed: set[Card] = set(view.hand)
    for cards in view.known.values():
        allowed.update(cards)
    if view.trump_card is not None:
        allowed.add(view.trump_card)
    for attack, _aseat, defence, _dseat in view.pairs:
        allowed.add(attack)
        if defence is not None:
            allowed.add(defence)
    for card, _seat in view.revealed:
        allowed.add(card)
    return allowed