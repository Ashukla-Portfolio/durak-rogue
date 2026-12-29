"""Game state model (T-04.1.1) and the conservation invariant (T-04.1.2).

GameState holds everything a match needs: seats, hands, deck, trump,
table (attack-defence pairs), discard, roles, the cap, the ranks in play,
revealed trumps, per-seat knowledge (S-31.1) and the attack submission
order of the turn (T-04.4.1).

Conservation (T-04.1.2): every card of the deal is in exactly one place at
every moment - a hand, the deck, the discard, the table (attack or defence
side of a pair) or the revealed list. check_conservation() enforces it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .cards import Card, Suit


@dataclass(slots=True)
class AttackCard:
    """An attack card on the table; `seat` played it (T-06.6.1)."""

    card: Card
    seat: int


@dataclass(slots=True)
class Pair:
    """One attack and, when beaten, the defence card paired with it."""

    attack: AttackCard
    defence: Card | None = None
    defender: int | None = None


@dataclass
class GameState:
    seed: int
    n_players: int
    total_cards: int
    hands: list[list[Card]] = field(default_factory=list)
    deck: list[Card] = field(default_factory=list)  # deck[0] is next to draw
    trump_suit: Suit | None = None
    trump_card: Card | None = None  # the face-up indicator, bottom of the deck
    discard: list[Card] = field(default_factory=list)
    pairs: list[Pair] = field(default_factory=list)
    attacker: int = 0
    lead_attacker: int = 0
    defender: int = 1
    phase: str = "lead"  # lead | offer | defend | over
    offer_queue: list[int] = field(default_factory=list)
    offer_pos: int = 0
    cap: int = 0
    ranks_in_play: set[int] = field(default_factory=set)
    revealed: list[tuple[Card, int]] = field(default_factory=list)  # (card, seat)
    knowledge: list[dict[Card, int]] = field(default_factory=list)  # seat -> {card: owner}
    attack_order: list[tuple[int, Card]] = field(default_factory=list)  # T-04.4.1
    defended_count: int = 0
    has_defended: bool = False  # current defender has played a defence this turn
    turn_number: int = 1
    out_order: list[int] = field(default_factory=list)
    deck_was_empty: bool = False
    finished: bool = False
    durak: int | None = None
    finishing_order: list[int] = field(default_factory=list)
    beaten: list[int] = field(default_factory=list)  # cards beaten per seat (T-19.3.4)
    taken: list[int] = field(default_factory=list)  # cards taken into hand per seat (T-19.3.4)

    # -- helpers ---------------------------------------------------------
    def hand(self, seat: int) -> list[Card]:
        return self.hands[seat]

    def holders(self) -> list[int]:
        return [s for s in range(self.n_players) if self.hands[s]]

    def undefended(self) -> list[Pair]:
        return [p for p in self.pairs if p.defence is None]

    def ranks(self) -> set[int]:
        return set(self.ranks_in_play)


def census(state: GameState) -> dict[Card, str]:
    """Map every card in play to its location string (debug + conservation)."""
    where: dict[Card, str] = {}

    def put(card: Card, loc: str) -> None:
        assert card not in where, f"card {card} in two places: {where.get(card)} and {loc}"
        where[card] = loc

    for seat, hand in enumerate(state.hands):
        for card in hand:
            put(card, f"hand[{seat}]")
    for card in state.deck:
        put(card, "deck")
    for card in state.discard:
        put(card, "discard")
    for pair in state.pairs:
        put(pair.attack.card, f"table.attack(seat {pair.attack.seat})")
        if pair.defence is not None:
            put(pair.defence, f"table.defence(seat {pair.defender})")
    for card, _seat in state.revealed:
        put(card, "revealed")
    return where


def check_conservation(state: GameState) -> None:
    """Raise AssertionError if a card is lost, duplicated or in two places."""
    where = census(state)
    assert len(where) == state.total_cards, (
        f"conservation: {len(where)} cards accounted, expected {state.total_cards}"
    )