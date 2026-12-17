"""Small helpers for turn-machine tests."""

from collections import Counter

from durak_engine import actions as A
from durak_engine.rules import play
from durak_engine.state import OFFER, GameState
from tests.engine_adapter import cards, state_from_spec


def make(players, hands, trump="H", **extra) -> GameState:
    """Build a state from a spec (see docs/rule-cases.md)."""
    return state_from_spec({"players": players, "trump": trump, "hands": hands, **extra})


def attack(state, seat, *texts):
    play(state, A.Attack(seat, tuple(cards(texts))))


def defend(state, card_text, target):
    play(state, A.Defend(state.defender, cards([card_text])[0], target))


def pass_round(state) -> list[int]:
    """Everyone offered passes until the round closes; returns who was offered, in order."""
    offered = []
    while state.phase == OFFER:
        offered.append(state.to_act)
        play(state, A.Pass(state.to_act))
    return offered


def all_cards(state) -> Counter:
    """Every card anywhere in the state (for conservation checks on partial states)."""
    found = Counter(state.deck + state.discard)
    for hand in state.hands:
        found.update(hand)
    for pair in state.table:
        found[pair.attack] += 1
        if pair.defence:
            found[pair.defence] += 1
    return found
