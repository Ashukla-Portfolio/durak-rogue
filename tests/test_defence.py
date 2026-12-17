"""F-06 defence and turn resolution: S-06.1, S-06.3 to S-06.7 (S-06.2 is in cases/defence.json)."""

from itertools import combinations

from durak_engine import actions as A
from durak_engine.cards import Card
from durak_engine.rules import play, validate
from durak_engine.state import DEFEND, OFFER
from tests.turn_helpers import all_cards, attack, defend, make, pass_round

TRUMPS_8 = ["8H", "9H", "10H", "JH", "QH", "KH", "AH", "8H#2"]


# --- S-06.1 / T-06.1.1 same-suit comparator ----------------------------------------------

def test_every_rank_pair_in_one_suit_is_accepted_exactly_when_higher():
    for attack_rank in range(2, 15):
        for defence_rank in range(2, 15):
            copy = 2 if defence_rank == attack_rank else 1          # equal rank = the twin card
            state = make(5, [["2D"], ["3D"], ["2D"], ["2D"], ["2D"]], trump="H",
                         table=[{"attack": str(Card(attack_rank, "S")), "by": 0}])
            card = Card(defence_rank, "S", copy)
            state.hands[1] = [card]
            reason = validate(state, A.Defend(1, card, 0))
            assert (reason is None) == (defence_rank > attack_rank), (attack_rank, defence_rank)


# --- S-06.3 / T-06.3.1 pairing -------------------------------------------------------

def test_three_attacks_two_defences_give_two_pairs_and_one_open_attack():
    state = make(3, [["7S", "7D", "7C", "2C"], ["8S", "8D", "3H", "4H", "5H", "6H"], ["2D"]])
    attack(state, 0, "7S", "7D", "7C")
    pass_round(state)
    defend(state, "8S", 0)
    pass_round(state)
    defend(state, "8D", 1)
    pass_round(state)
    bound = [p for p in state.table if p.defence]
    assert len(bound) == 2 and len(state.table) - len(bound) == 1
    assert state.phase == DEFEND                      # paired cards stay until the turn ends
    assert validate(state, A.Defend(1, Card(3, "H"), 0)) == A.ALREADY_DEFENDED
    assert validate(state, A.Defend(1, Card(3, "H"), 5)) == A.NO_SUCH_ATTACK


# --- S-06.4 / T-06.4.1, T-06.4.2 defender's choice above the cap ------------------------------

def eight_attacks(defender_hand):
    """8 sevens on the table (seat 0 played 6, seat 2 played the last 2), trump H."""
    table = [{"attack": c, "by": 0} for c in ("7S", "7D", "7C", "7S#2", "7H", "7H#2")]
    table += [{"attack": c, "by": 2} for c in ("7D#2", "7C#2")]
    return make(5, [["2C"] * 6, defender_hand, ["3C", "4C", "5C"], ["2D"], ["3D"]],
                trump="H", table=table, phase="defend")


def test_any_6_of_8_attacks_can_be_chosen_20_choices():
    for choice in list(combinations(range(8), 6))[:20]:
        state = eight_attacks(list(TRUMPS_8))
        turn = state.turn
        for i, target in enumerate(choice):
            defend(state, TRUMPS_8[i], target)
            if i < 5:
                assert state.turn == turn and state.phase == OFFER   # not yet at the cap
                pass_round(state)
        assert state.turn == turn + 1 and state.last_result["success"]   # success on the 6th


def test_success_at_cap_4_on_the_4th_defence():
    state = eight_attacks(["8H", "9H", "10H", "JH"])
    assert state.cap == 4
    turn = state.turn
    for i, card in enumerate(["8H", "9H", "10H", "JH"]):
        defend(state, card, i)
        if state.turn == turn:
            pass_round(state)
    assert state.turn == turn + 1 and state.last_result["success"]


def test_the_engine_has_no_undo_action():
    assert not any("undo" in name for name in A.ACTION_TYPES)


# --- S-06.5 / T-06.5.1 failed defence ------------------------------------------------------

def test_take_gives_the_defender_every_card_and_the_next_seat_attacks():
    hands = [["7S", "7D", "7C", "2C"], ["8S", "8D", "3H", "4H", "5H", "6H", "2S", "3S"], ["2D"], ["3D"]]
    state = make(4, hands)
    before = all_cards(state)
    attack(state, 0, "7S", "7D", "7C")
    pass_round(state)
    defend(state, "8S", 0); pass_round(state)
    defend(state, "8D", 1); pass_round(state)
    size = len(state.hands[1])                       # 6 left after two defences
    play(state, A.Take(1))
    assert len(state.hands[1]) == size + 5 == 11     # 3 attacks + 2 defences
    assert state.table == [] and state.last_result["success"] is False
    assert state.attacker == 2                       # the seat after the defender
    assert all_cards(state) == before                # nothing created or lost


# --- S-06.6 / T-06.6.1, T-06.6.2 card owners and returns after a transfer ---------------------

def test_every_card_maps_to_its_player_after_a_three_seat_transfer_chain():
    state = make(3, [["7S", "2C"], ["7C", "3S"], ["7D", "4S"]])
    attack(state, 0, "7S"); pass_round(state)
    play(state, A.Transfer(1, (Card(7, "C"),))); pass_round(state)
    play(state, A.Transfer(2, (Card(7, "D"),))); pass_round(state)
    assert state.defender == 0
    assert [(str(p.attack), p.by) for p in state.table] == [("7S", 0), ("7C", 1), ("7D", 2)]


def test_undefended_cards_return_to_who_played_them_not_to_the_transferrer():
    state = make(3, [["7S", "7D", "2D"], ["7C", "3S"], ["8C"]])
    attack(state, 0, "7S", "7D"); pass_round(state)
    play(state, A.Transfer(1, (Card(7, "C"),)))
    assert state.defender == 2 and state.cap == 1
    pass_round(state)
    defend(state, "8C", 2)                           # C defends only 7C: cap 1 reached
    assert state.last_result["success"]
    assert sorted(map(str, state.hands[0])) == ["2D", "7D", "7S"]   # A gets 7S and 7D back
    assert list(map(str, state.hands[1])) == ["3S"]                  # nothing returns to B


# --- S-06.7 / T-06.7.1, T-06.7.2 returns without a transfer, before the draw ---------------------

def test_two_undefended_cards_return_and_one_player_gets_both():
    state = eight_attacks(list(TRUMPS_8))
    before = all_cards(state)
    for i in range(6):                               # defend the six seat-0 cards
        defend(state, TRUMPS_8[i], i)
        if state.phase == OFFER:
            pass_round(state)
    assert sorted(state.last_result["returned"]) == [[2, "7C#2"], [2, "7D#2"]]
    assert len(state.hands[2]) == 5                  # 3 left + both returned cards
    assert all_cards(state) == before


def test_cards_are_returned_before_the_draw_queue_is_built():
    state = eight_attacks(list(TRUMPS_8))
    state.deck = [Card(2, "S", 0)] * 3               # 3 filler cards to draw
    for i in range(6):
        defend(state, TRUMPS_8[i], i)
        if state.phase == OFFER:
            pass_round(state)
    # Seat 0 already holds 6; seat 2 holds 5 after the return and draws 1; the
    # defender (2 left) draws the last 2. Returning after the draw would give seat 2 eight.
    assert len(state.hands[0]) == 6
    assert len(state.hands[2]) == 6
    assert len(state.hands[1]) == 4 and state.deck == []
