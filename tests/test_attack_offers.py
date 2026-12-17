"""F-05 attack legality and offer rounds: S-05.1, S-05.2, S-05.3, S-05.5, S-05.6."""

import random

from durak_engine import actions as A
from durak_engine.legal import legal_options, random_choice
from durak_engine.rules import play, validate
from durak_engine.state import DEFEND, OFFER, OPEN, new_game, ranks_in_play, state_hash
from tests.engine_adapter import cards
from tests.turn_helpers import attack, defend, make, pass_round


def hands_for(n):
    """Each seat holds two low cards (partial states need not be a real deal)."""
    return [[f"{2 + s}C", f"{3 + s}D"] for s in range(n)]


# --- S-05.1 / T-05.1.1 opening attack ---------------------------------------------------

def test_only_the_attacker_can_open_for_every_player_count():
    for n in range(2, 9):
        state = make(n, hands_for(n), attacker=0)
        for seat in range(n):
            reason = validate(state, A.Attack(seat, (state.hands[seat][0],)))
            assert reason == (None if seat == 0 else A.NOT_YOUR_TURN), (n, seat)


def test_any_card_is_accepted_as_the_opener():
    state = new_game(4, seed=3)
    for card in state.hands[state.attacker]:
        assert validate(state, A.Attack(state.attacker, (card,))) is None


# --- S-05.2 / T-05.2.1 ranks in play --------------------------------------------------

def test_ranks_in_play_match_the_table_after_each_of_20_actions_and_clear_at_turn_end():
    state, rng = new_game(3, seed=11), random.Random(11)
    turn = state.turn
    for _ in range(20):
        play(state, random_choice(rng.choice(legal_options(state)), rng))
        on_table = {p.attack.rank for p in state.table} | {p.defence.rank for p in state.table if p.defence}
        assert ranks_in_play(state) == on_table
        if state.turn != turn:                       # a turn ended: nothing is in play
            assert ranks_in_play(state) == set()
            turn = state.turn


# --- S-05.3 / T-05.3.1 no limit on attack cards -----------------------------------------

def test_six_player_turn_accepts_all_ten_attack_cards():
    hands = [["7S", "7H", "7D", "7C", "7S#2"],       # attacker
             ["9H", "10H", "JH", "QH", "KH", "AH", "9H#2", "10H#2"],  # defender: 8 trumps
             ["7H#2", "7D#2", "9D"], ["2S"], ["2S#2"], ["7C#2", "9C"]]
    state = make(6, hands, trump="H")
    attack(state, 0, "7S", "7H", "7D", "7C", "7S#2")         # 5 cards; seat 0 is now empty
    attack(state, state.to_act, "7H#2", "7D#2")              # seat 2 adds 2 -> 7
    while state.to_act != 5:
        play(state, A.Pass(state.to_act))
    attack(state, 5, "7C#2")                                 # seat 5 adds 1 -> 8
    pass_round(state)
    defend(state, "9H", 0)                                   # a 9 is now in play
    attack(state, 2, "9D")                                   # -> 9
    while state.to_act != 5:
        play(state, A.Pass(state.to_act))
    attack(state, 5, "9C")                                   # -> 10
    assert len(state.table) == 10 and state.cap == 6         # obligation stays the cap


# --- S-05.5 / T-05.5.1 the defender can never add cards ------------------------------------

def test_defender_add_attempts_are_rejected_and_change_nothing():
    attempts = 0
    for n in range(2, 9):
        hands = [["2C"] for _ in range(n)]
        hands[1] = ["7C", "7D", "8S"]
        for phase, to_act in (("offer", 0), ("defend", None), ("offer", 0)):
            extra = {"to_act": to_act} if to_act is not None else {}
            state = make(n, hands, table=[{"attack": "7S", "by": 0, "defence": None}], phase=phase, **extra)
            before = state_hash(state)
            card = "7C" if attempts % 2 == 0 else "8S"
            assert validate(state, A.Attack(1, tuple(cards([card])))) == A.NOT_ELIGIBLE
            assert state_hash(state) == before
            attempts += 1
    assert attempts >= 20


# --- S-05.6 / T-05.6.1 offer order ------------------------------------------------------

def test_five_player_offers_go_clockwise_from_the_attacker_skipping_the_defender():
    # The plan numbers seats 1-5; here seats are 0-4: attacker 0, defender 1.
    state = make(5, [["7S", "2C"], ["3D"], ["4D"], ["5D"], ["6D"]])
    attack(state, 0, "7S")
    assert pass_round(state) == [0, 2, 3, 4]


def test_eight_player_offers_go_only_to_the_four_eligible_seats():
    state = make(8, [["7S", "2C"], ["3D"], ["4D"], ["5D"], ["6D"], ["8D"], ["9D"], ["10D"]])
    attack(state, 0, "7S")
    assert pass_round(state) == [0, 2, 3, 7]


def test_adding_a_card_restarts_the_cycle():
    state = make(3, [["7S", "2C"], ["3D"], ["7D", "4D"]])
    attack(state, 0, "7S")
    play(state, A.Pass(0))
    attack(state, 2, "7D")                   # seat 2 adds: seat 0 must be asked again
    assert state.to_act == 0
    assert pass_round(state) == [0, 2]


# --- S-05.6 / T-05.6.2, T-05.6.3 a round after every defence; closing and success ----------

def test_three_defences_give_four_rounds_and_end_in_success_with_cap_6():
    state = make(3, [["7S", "7D", "7C", "2C"], ["8S", "8D", "8C", "3H", "4H", "5H"], ["2D"]])
    assert state.cap == 6
    turn, rounds = state.turn, 0
    attack(state, 0, "7S", "7D", "7C")                       # 3 attacks
    rounds += 1
    pass_round(state)
    for target, card in enumerate(("8S", "8D", "8C")):
        assert state.phase == DEFEND
        defend(state, card, target)
        if state.phase == OFFER:
            rounds += 1
            pass_round(state)
    assert rounds == 4
    assert state.turn == turn + 1 and state.phase == OPEN     # the turn ended...
    assert state.last_result["success"] is True              # ...as a success
    assert state.attacker == 1                               # the defender attacks next
