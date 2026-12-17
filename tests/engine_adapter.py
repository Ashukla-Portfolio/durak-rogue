"""Build engine states from short test specs, and the real rule-case adapter.

A spec uses the rule-case fields from docs/rule-cases.md (players, trump,
hands, table, attacker, defender, phase, to_act, cap, deck, ...). States built
this way are partial game situations, so card conservation is not expected.
"""

from durak_engine.actions import action_from_dict
from durak_engine.cards import Card, parse_card
from durak_engine.rules import validate
from durak_engine.state import DEFEND, OFFER, OPEN, GameState, Pair, defence_cap, next_active


def cards(texts) -> list[Card]:
    return [parse_card(t) for t in texts]


def state_from_spec(spec: dict) -> GameState:
    players, trump = spec["players"], spec["trump"]
    hands = [cards(h) for h in spec["hands"]]
    table = [Pair(parse_card(p["attack"]), p["by"], i,
                  parse_card(p["defence"]) if p.get("defence") else None)
             for i, p in enumerate(spec.get("table", []))]

    # Deck: an explicit list of cards (top = last), or just a count of filler cards.
    deck_spec = spec.get("deck", 0)
    if isinstance(deck_spec, list):
        deck = [c if isinstance(c, Card) else parse_card(c) for c in deck_spec]
    else:
        deck = [Card(2, "S", 0)] * deck_spec          # copy 0 = filler, never a real card
    trump_card = parse_card(spec["trump_card"]) if "trump_card" in spec else Card(14, trump, 0)

    state = GameState(players=players, hands=hands, deck=deck, trump_card=trump_card,
                      attacker=spec.get("attacker", 0), defender=0, cap=0, table=table)
    state.defender = spec["defender"] if "defender" in spec else next_active(state, state.attacker)
    state.phase = spec.get("phase", OPEN if not table else DEFEND)
    if state.phase == DEFEND:
        state.to_act = state.defender
    else:
        state.to_act = spec.get("to_act", state.attacker)
    state.defences = sum(1 for p in table if p.defence)
    state.cap = spec.get("cap", defence_cap(len(hands[state.defender]) + state.defences))
    state.seq = len(table)
    state.passed = set(spec.get("passed", []))
    state.submit_order = list(dict.fromkeys(p.by for p in table))   # first-play order
    state.revealed = [(seat, parse_card(c)) for seat, c in spec.get("revealed", [])]
    return state


def engine_adapter(case: dict) -> str:
    """Rule-case adapter backed by the real engine: 'accepted' or a reason code."""
    reason = validate(state_from_spec(case), action_from_dict(case["action"]))
    return "accepted" if reason is None else reason


__all__ = ["cards", "state_from_spec", "engine_adapter", "OFFER"]
