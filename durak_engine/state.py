"""Game state model and seat helpers (S-04.1, S-04.2, S-04.3, S-04.6, S-05.4).

The state is plain data so it can be serialised, hashed and replayed.
Seats are numbered 0..players-1; clockwise means increasing seat index (A-07).
"""

import hashlib
import json
import random
from collections import Counter
from dataclasses import dataclass, field

from durak_engine.cards import Card, build_deck, parse_card
from durak_engine.deal import HAND_SIZE, prepare

# Phases of a turn
OPEN = "open"       # the attacker must open with one or more same-rank cards
OFFER = "offer"     # pile-on offer round: `to_act` may add cards or pass (R-16)
DEFEND = "defend"   # the defender must defend one card, transfer, reveal or take
OVER = "over"       # the game has ended; `durak` is set

MAX_CAP = 6         # a defender never has to defend more than 6 cards (R-07)
PILE_ON_REACH = 2   # with 6+ players only 2 seats each side of the defender may add (R-06)


@dataclass
class Pair:
    """One attack card on the table and the defence card on it, if any."""
    attack: Card
    by: int                    # seat that played the attack card (owner, R-12)
    seq: int                   # submission order within the turn (T-04.4.1)
    defence: Card | None = None


@dataclass
class GameState:
    players: int
    hands: list[list[Card]]
    deck: list[Card]                      # last element = top of the deck
    trump_card: Card                      # face-up card at the bottom; its suit is trump
    attacker: int                         # lead attacker: opened the turn or last transferred
    defender: int
    cap: int                              # how many attacks the defender must beat (R-07)
    phase: str = OPEN
    to_act: int | None = None             # the one seat whose move it is
    table: list[Pair] = field(default_factory=list)
    discard: list[Card] = field(default_factory=list)
    defences: int = 0                     # defence cards played this turn
    passed: set[int] = field(default_factory=set)       # seats that passed since the last add
    submit_order: list[int] = field(default_factory=list)  # seats in order of first card played
    revealed: list[tuple[int, Card]] = field(default_factory=list)  # (seat, card) this turn
    seq: int = 0                          # next attack sequence number this turn
    turn: int = 1
    durak: int | None = None
    # How the previous turn ended, for the UI: {"success", "defender", "returned": [[seat, card], ...]}
    last_result: dict | None = None

    @property
    def trump(self) -> str:
        return self.trump_card.suit


# --- creating a game ------------------------------------------------------------

def new_game(players: int, seed: int) -> GameState:
    """Set up a fresh game: first-player draw, deal, trump, first turn."""
    setup = prepare(players, random.Random(seed))
    state = GameState(players=players, hands=setup["hands"], deck=setup["deck"],
                      trump_card=setup["trump_card"], attacker=setup["first"],
                      defender=0, cap=0)
    begin_turn(state, setup["first"])
    state.turn = 1
    return state


def begin_turn(state: GameState, attacker: int) -> None:
    """Reset the table and roles for a new turn led by `attacker`."""
    state.attacker = attacker
    state.defender = next_active(state, attacker)
    state.cap = defence_cap(len(state.hands[state.defender]))
    state.phase, state.to_act = OPEN, attacker
    state.table, state.defences, state.seq = [], 0, 0
    state.passed, state.submit_order, state.revealed = set(), [], []
    state.turn += 1


def defence_cap(hand_size: int) -> int:
    """R-07 / S-04.3: min(6, hand size when defending starts)."""
    return min(MAX_CAP, hand_size)


# --- seats and rotation -----------------------------------------------------------

def next_active(state: GameState, seat: int) -> int | None:
    """Next seat clockwise after `seat` that still holds cards (R-04), or None."""
    for step in range(1, state.players):
        candidate = (seat + step) % state.players
        if state.hands[candidate]:
            return candidate
    return None


def first_active_from(state: GameState, seat: int) -> int | None:
    """`seat` itself if it holds cards, otherwise the next active seat."""
    return seat if state.hands[seat] else next_active(state, seat)


def next_attacker(state: GameState, success: bool) -> int | None:
    """Who attacks next (R-09, S-04.2): after a success the defender (or the next
    seat holding cards if they have none); after a failure the seat after the defender."""
    if success:
        return first_active_from(state, state.defender)
    return next_active(state, state.defender)


def ring(state: GameState) -> list[int]:
    """Seats that count for seat distance: those holding cards, plus the defender."""
    return [s for s in range(state.players) if state.hands[s] or s == state.defender]


def seat_distance(state: GameState, a: int, b: int) -> int:
    """Seats between a and b the short way round, ignoring empty-handed seats (S-04.6)."""
    seats = ring(state)
    gap = abs(seats.index(a) - seats.index(b))
    return min(gap, len(seats) - gap)


def eligible_seats(state: GameState) -> list[int]:
    """Seats allowed to pile on now (R-06, S-05.4): never the defender, must hold
    cards, and within 2 seats of the defender (automatically true for <= 5 players)."""
    return [s for s in ring(state)
            if s != state.defender and state.hands[s]
            and seat_distance(state, s, state.defender) <= PILE_ON_REACH]


# --- table queries ---------------------------------------------------------------

def ranks_in_play(state: GameState) -> set[int]:
    """Ranks of every attack and defence card on the table (R-05)."""
    ranks = {pair.attack.rank for pair in state.table}
    ranks |= {pair.defence.rank for pair in state.table if pair.defence}
    return ranks


def table_cards(state: GameState) -> list[Card]:
    cards = []
    for pair in state.table:
        cards.append(pair.attack)
        if pair.defence:
            cards.append(pair.defence)
    return cards


def undefended(state: GameState) -> list[int]:
    """Indices of attacks on the table that have no defence yet."""
    return [i for i, pair in enumerate(state.table) if pair.defence is None]


# --- conservation (T-04.1.2) -----------------------------------------------------------

def conservation_problems(state: GameState) -> list[str]:
    """Compare every card in the game with a full deck. Empty list = conserved."""
    present = Counter(table_cards(state) + state.deck + state.discard)
    for hand in state.hands:
        present.update(hand)
    expected = Counter(build_deck(state.players))
    problems = [f"missing {card}" for card in expected - present]
    problems += [f"extra {card}" for card in present - expected]
    return problems


# --- serialisation and hashing (T-04.1.1, T-08.2.2) --------------------------------------

def to_dict(state: GameState) -> dict:
    """Plain-JSON form of the full state (includes hidden information)."""
    return {
        "players": state.players,
        "hands": [[str(c) for c in hand] for hand in state.hands],
        "deck": [str(c) for c in state.deck],
        "trump_card": str(state.trump_card),
        "attacker": state.attacker, "defender": state.defender, "cap": state.cap,
        "phase": state.phase, "to_act": state.to_act,
        "table": [{"attack": str(p.attack), "by": p.by, "seq": p.seq,
                   "defence": str(p.defence) if p.defence else None} for p in state.table],
        "discard": [str(c) for c in state.discard],
        "defences": state.defences, "passed": sorted(state.passed),
        "submit_order": state.submit_order,
        "revealed": [[seat, str(card)] for seat, card in state.revealed],
        "seq": state.seq, "turn": state.turn, "durak": state.durak,
        "last_result": state.last_result,
    }


def from_dict(data: dict) -> GameState:
    """Inverse of to_dict."""
    cards = lambda items: [parse_card(t) for t in items]
    return GameState(
        players=data["players"], hands=[cards(h) for h in data["hands"]],
        deck=cards(data["deck"]), trump_card=parse_card(data["trump_card"]),
        attacker=data["attacker"], defender=data["defender"], cap=data["cap"],
        phase=data["phase"], to_act=data["to_act"],
        table=[Pair(parse_card(p["attack"]), p["by"], p["seq"],
                    parse_card(p["defence"]) if p["defence"] else None) for p in data["table"]],
        discard=cards(data["discard"]), defences=data["defences"], passed=set(data["passed"]),
        submit_order=list(data["submit_order"]),
        revealed=[(seat, parse_card(card)) for seat, card in data["revealed"]],
        seq=data["seq"], turn=data["turn"], durak=data["durak"],
        last_result=data.get("last_result"))


def state_hash(state: GameState) -> str:
    """SHA-256 of the canonical JSON form; equal states give equal hashes."""
    text = json.dumps(to_dict(state), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


__all__ = ["OPEN", "OFFER", "DEFEND", "OVER", "HAND_SIZE", "Pair", "GameState", "new_game",
           "begin_turn", "defence_cap", "next_active", "first_active_from", "eligible_seats",
           "seat_distance", "ranks_in_play", "undefended", "conservation_problems",
           "to_dict", "from_dict", "state_hash"]
