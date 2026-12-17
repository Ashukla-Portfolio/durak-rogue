"""S-08.3 per-seat views (T-08.3.1, T-08.3.2) and T-07.3.2 revealed cards in views."""

import dataclasses

from durak_engine import actions as A
from durak_engine.cards import parse_card
from durak_engine.rules import play
from durak_engine.state import new_game
from durak_engine.views import SeatView, view_for, view_to_dict
from tests.corpus import state_corpus
from tests.turn_helpers import attack, make, pass_round

REQUIRED = {"hand", "hand_sizes", "table", "trump_card", "trump", "deck_count", "revealed", "discard_count"}


def card_strings(value) -> set[str]:
    """Every card-looking string anywhere inside a JSON-like value."""
    found = set()
    if isinstance(value, str):
        try:
            parse_card(value)
            found.add(value)
        except (ValueError, KeyError, IndexError):
            pass
    elif isinstance(value, dict):
        for v in value.values():
            found |= card_strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            found |= card_strings(v)
    return found


# --- T-08.3.1 view projection --------------------------------------------------------

def test_view_has_the_listed_fields_for_every_player_count():
    for n in range(2, 9):
        state = new_game(n, seed=n)
        for seat in range(n):
            view = view_for(state, seat)
            assert REQUIRED <= {f.name for f in dataclasses.fields(view)}
            assert list(view.hand) == state.hands[seat]
            assert list(view.hand_sizes) == [len(h) for h in state.hands]
            assert view.deck_count == len(state.deck)


def test_the_view_type_has_no_field_for_other_hands_or_the_deck():
    names = {f.name for f in dataclasses.fields(SeatView)}
    assert "hands" not in names and "deck" not in names


# --- T-08.3.2 leak test -----------------------------------------------------------------

def test_no_foreign_unrevealed_card_or_deck_order_in_100_states():
    hits = 0
    for state in state_corpus(100):
        revealed = {str(c) for _, c in state.revealed}
        visible_deck_card = {str(state.deck[0])} if state.deck else set()
        for seat in range(state.players):
            shown = card_strings(view_to_dict(view_for(state, seat)))
            foreign = {str(c) for s in range(state.players) if s != seat for c in state.hands[s]}
            hits += len(shown & (foreign - revealed))                 # other players' secrets
            hits += len(shown & ({str(c) for c in state.deck} - visible_deck_card))  # deck order
    assert hits == 0


# --- T-07.3.2 revealed cards appear in every view until the turn ends -------------------------

def test_revealed_card_is_shown_to_everyone_only_during_its_turn():
    state = make(4, [["7S", "2C"], ["7H", "3S"], ["4S", "5S"], ["6S"]], trump="H")
    attack(state, 0, "7S"); pass_round(state)
    play(state, A.Reveal(1, parse_card("7H")))
    for seat in (0, 2, 3):
        shown = card_strings(view_to_dict(view_for(state, seat)))
        assert "7H" in shown and "3S" not in shown           # the reveal, and nothing else of seat 1
    pass_round(state)
    play(state, A.Take(2))                                   # the turn ends
    for seat in (0, 2, 3):
        assert "7H" not in card_strings(view_to_dict(view_for(state, seat)))
