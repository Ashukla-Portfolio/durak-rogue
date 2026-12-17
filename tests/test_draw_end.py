"""F-04 draw phase and game end: S-04.4 (T-04.4.1, T-04.4.2) and S-04.5 (T-04.5.1)."""

import random

from durak_engine import actions as A
from durak_engine.cards import Card, parse_card
from durak_engine.legal import legal_options, random_choice
from durak_engine.rules import draw_queue, play
from durak_engine.state import OVER, new_game
from tests.turn_helpers import attack, defend, make, pass_round


def numbered_deck(count):
    """Distinct filler cards (negative copy numbers never clash with real cards).
    deck[-1] is the top card and is drawn first."""
    return [Card(2 + i % 13, "SHDC"[i // 13 % 4], -(i + 1)) for i in range(count)]


def drawn_by(state, seat, deck):
    return [c for c in state.hands[seat] if c in deck]


# --- T-04.4.1 attack submission log -------------------------------------------------------

def test_every_attack_card_is_logged_with_seat_and_sequence_in_100_games():
    checked = 0
    for game_no in range(100):
        n = 2 + game_no % 7
        state, rng = new_game(n, seed=game_no), random.Random(game_no)
        while state.phase != OVER:
            action = random_choice(rng.choice(legal_options(state)), rng)
            before = len(state.table)
            turn = state.turn
            play(state, action)
            if isinstance(action, (A.Attack, A.Transfer)) and state.turn == turn:
                added = state.table[before:]
                assert [p.attack for p in added] == list(action.cards)
                assert all(p.by == action.seat for p in added)
                assert [p.seq for p in state.table] == list(range(len(state.table)))
                checked += len(added)
    assert checked > 1000


# --- S-04.4 / T-04.4.2 draw queue -----------------------------------------------------------

def test_five_player_draw_order_is_attack_order_then_defender():
    deck = numbered_deck(12)
    state = make(5, [["7S", "2C"], ["8S", "9S", "10S", "JS", "QS", "KS"], ["7D", "3C"], ["7C", "4C"], ["5C"]],
                 deck=list(deck))
    attack(state, 0, "7S")                      # A1 = seat 0
    play(state, A.Pass(0)); play(state, A.Pass(2))
    attack(state, 3, "7C")                      # A2 = seat 3
    play(state, A.Pass(4)); play(state, A.Pass(0))
    attack(state, 2, "7D")                      # A3 = seat 2
    pass_round(state)
    assert draw_queue(state) == [0, 3, 2, 1]
    play(state, A.Take(1))
    # Each attacker drew to 6 in queue order, taking cards off the top in turn.
    top_first = list(reversed(deck))
    assert drawn_by(state, 0, deck) == top_first[0:5]
    assert drawn_by(state, 3, deck) == top_first[5:10]
    assert drawn_by(state, 2, deck) == top_first[10:12]     # deck runs out here
    assert drawn_by(state, 1, deck) == []                   # holds 9 anyway; nothing left


def test_an_empty_deck_stops_drawing_mid_queue():
    deck = numbered_deck(3)
    state = make(3, [["7S", "2C"], ["8S", "3D"], ["7D", "4C"]], deck=list(deck))
    attack(state, 0, "7S"); play(state, A.Pass(0))
    attack(state, 2, "7D"); pass_round(state)
    play(state, A.Take(1))
    assert len(drawn_by(state, 0, deck)) == 3 and drawn_by(state, 2, deck) == []


def test_transfer_by_play_is_queued_and_reveal_only_is_not():
    state = make(4, [["7S", "2C"], ["7C", "3C"], ["7H", "4C"], ["5C"]], trump="H", deck=numbered_deck(20))
    attack(state, 0, "7S"); pass_round(state)
    play(state, A.Transfer(1, (parse_card("7C"),))); pass_round(state)   # seat 1 played a card
    play(state, A.Reveal(2, parse_card("7H"))); pass_round(state)        # seat 2 only showed one
    assert draw_queue(state) == [0, 1, 3]
    play(state, A.Take(3))
    assert len(state.hands[2]) == 2                                      # the revealer did not draw


def test_player_who_ends_as_defender_draws_last_only():
    state = make(3, [["7S", "2C"], ["7C", "3C"], ["7D", "4C"]], deck=numbered_deck(20))
    attack(state, 0, "7S"); pass_round(state)
    play(state, A.Transfer(1, (parse_card("7C"),))); pass_round(state)
    play(state, A.Transfer(2, (parse_card("7D"),))); pass_round(state)
    assert state.defender == 0 and draw_queue(state) == [1, 2, 0]


# --- S-04.5 / T-04.5.1 game end --------------------------------------------------------------

def test_last_player_holding_cards_is_durak():
    state = make(2, [["7S"], ["8S", "3D"]])                  # deck empty
    attack(state, 0, "7S")                                   # seat 0 is now empty
    defend(state, "8S", 0)                                   # nobody can add: success
    assert state.phase == OVER and state.durak == 1


def test_last_two_emptying_together_makes_the_defender_durak():
    state = make(2, [["7S"], ["8S"]])
    attack(state, 0, "7S")
    defend(state, "8S", 0)                                   # cap 1 reached; both now empty
    assert state.phase == OVER and state.durak == 1


def test_game_continues_while_two_players_hold_cards():
    state = make(3, [["7S"], ["8S", "3D"], ["4D"]])
    attack(state, 0, "7S"); pass_round(state)
    defend(state, "8S", 0); pass_round(state)
    assert state.phase != OVER and state.attacker == 1        # seats 1 and 2 still hold cards
