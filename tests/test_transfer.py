"""F-07 transfer: S-07.1 to S-07.4 (validation-only cases are in cases/transfer.json)."""

from durak_engine import actions as A
from durak_engine.cards import Card, parse_card
from durak_engine.legal import TransferOption, legal_options
from durak_engine.rules import play, validate
from durak_engine.state import DEFEND, begin_turn, state_hash
from tests.turn_helpers import attack, defend, make, pass_round


def transfer(state, seat, *texts):
    play(state, A.Transfer(seat, tuple(parse_card(t) for t in texts)))


# --- S-07.1 / T-07.1.1, T-07.1.2, T-07.1.3 same-rank transfer ------------------------------

def test_transfer_adds_the_card_and_moves_the_attack_clockwise():
    state = make(4, [["7S", "7D", "2C"], ["7C", "3S"], ["4S", "5S", "6S"], ["2D"]])
    attack(state, 0, "7S", "7D"); pass_round(state)
    before = [p.attack for p in state.table]
    transfer(state, 1, "7C")
    assert [p.attack for p in state.table] == before + [parse_card("7C")]
    assert state.defender == 2 and state.cap == 3            # next seat; cap from its hand


def test_multi_card_transfer_adds_every_card():
    state = make(3, [["7S", "2C"], ["7C", "7D", "3S"], ["4S", "5S"]])
    attack(state, 0, "7S"); pass_round(state)
    transfer(state, 1, "7C", "7D")
    assert len(state.table) == 3 and state.defender == 2


def test_three_seat_chain_can_go_all_the_way_round_and_continue():
    state = make(3, [["7S", "7H", "2C"], ["7C", "3S"], ["7D", "4S"]], trump="S")
    attack(state, 0, "7S"); pass_round(state)
    transfer(state, 1, "7C"); pass_round(state)
    transfer(state, 2, "7D"); pass_round(state)
    assert state.defender == 0                                # A -> B -> C -> A
    transfer(state, 0, "7H"); pass_round(state)
    assert state.defender == 1 and len(state.table) == 4      # and on to B again


def test_transfer_after_the_first_defence_is_rejected_and_changes_nothing():
    state = make(3, [["7S", "7D", "2C"], ["9S", "7C", "3S"], ["4S"]])
    attack(state, 0, "7S", "7D"); pass_round(state)
    defend(state, "9S", 0); pass_round(state)
    before = state_hash(state)
    assert validate(state, A.Transfer(1, (parse_card("7C"),))) == A.DEFENCE_STARTED
    assert state_hash(state) == before


# --- S-07.2 / T-07.2.1 trump of the rank in play: beat or transfer -------------------------

def test_trump_of_matching_rank_can_beat_or_transfer_20_cases():
    cases = 0
    for trump in "SHDC":
        plain = [s for s in "SHDC" if s != trump]
        for rank in ("7", "9", "J", "Q", "K"):
            state = make(3, [["2D"], [f"{rank}{trump}", "3C"], ["4C"]], trump=trump,
                         table=[{"attack": f"{rank}{plain[0]}", "by": 0}], phase="defend")
            options = legal_options(state)
            trump_card = parse_card(f"{rank}{trump}")
            assert A.Defend(1, trump_card, 0) in options                         # beat it
            assert any(isinstance(o, TransferOption) and trump_card in o.pool for o in options)
            assert A.Reveal(1, trump_card) in options                            # or show it
            cases += 1
    assert cases == 20


def test_against_a_trump_attack_any_card_of_that_rank_may_transfer():
    state = make(3, [["2D"], ["7C", "7S"], ["4C"]], trump="H",
                 table=[{"attack": "7H", "by": 0}], phase="defend")
    pools = [o.pool for o in legal_options(state) if isinstance(o, TransferOption)]
    assert pools and set(pools[0]) == {parse_card("7C"), parse_card("7S")}


# --- S-07.3 / T-07.3.1 reveal a trump to transfer -------------------------------------------

def test_reveal_keeps_the_card_in_hand_and_flags_it():
    state = make(3, [["7S", "2C"], ["7H", "3S"], ["4S"]])
    attack(state, 0, "7S"); pass_round(state)
    play(state, A.Reveal(1, parse_card("7H")))
    assert len(state.hands[1]) == 2 and parse_card("7H") in state.hands[1]
    assert state.revealed == [(1, parse_card("7H"))] and state.defender == 2


def test_same_card_can_be_revealed_in_5_different_turns():
    sevens = ["7S", "7D", "7C", "7S#2", "7D#2"]
    state = make(5, [sevens + ["2C"], ["7H", "3S"], ["4S"], ["5S"], ["6S"]])
    for turn_no, seven in enumerate(sevens):
        begin_turn(state, 0)                                   # scripted: seat 0 attacks seat 1
        attack(state, 0, seven); pass_round(state)
        play(state, A.Reveal(1, parse_card("7H")))
        assert state.revealed == [(1, parse_card("7H"))]
        pass_round(state)
        play(state, A.Take(state.defender))                    # the next seat takes; turn ends
        assert state.revealed == []                            # hidden again after the turn
        assert parse_card("7H") in state.hands[1]


def test_reveals_are_unlimited_within_a_turn_for_the_engine():
    # Two players left in a two-deck game, each holding the trump 7.
    state = make(5, [["7S", "7H", "2C"], ["7H#2", "3S"], [], [], []])
    attack(state, 0, "7S"); pass_round(state)
    for _ in range(3):
        play(state, A.Reveal(1, parse_card("7H#2"))); pass_round(state)
        play(state, A.Reveal(0, parse_card("7H"))); pass_round(state)
    assert state.phase == DEFEND and len(state.revealed) == 6


# --- S-07.4 / T-07.4.1 cap after a transfer ----------------------------------------------

def test_new_defender_cap_is_their_hand_size_and_success_after_three():
    state = make(5, [["7S", "7D", "7C", "7S#2", "7D#2", "2C"], ["7C#2", "3S"],
                     ["8H", "9H", "10H"], ["4S"], ["5S"]], trump="H")
    attack(state, 0, "7S", "7D", "7C", "7S#2", "7D#2"); pass_round(state)
    transfer(state, 1, "7C#2")
    assert len(state.table) == 6 and state.cap == 3
    turn = state.turn
    pass_round(state)
    for i, card in enumerate(("8H", "9H", "10H")):
        defend(state, card, i)
        if state.turn == turn:
            pass_round(state)
    assert state.turn == turn + 1 and state.last_result["success"]
