"""Unit tests for the engine's rule primitives (E-02).

Covers the comparators (T-06.1.1, T-06.2.1), role resolution, seat
distance and the defence cap (T-04.2.1, T-04.3.1, T-04.6.1, T-04.6.2),
the conservation invariant (T-04.1.2), the pairing/take/discard helpers
(T-06.3.1, T-06.5.1, T-06.6.2, T-06.7.1), pile-on eligibility (T-05.4.1,
T-05.4.2, T-05.5.1, T-05.6.1) and the knowledge base (T-31.1.1).
"""

from __future__ import annotations

import pytest

from durak_engine import defence, knowledge, roles
from durak_engine.cards import Card, Rank, Suit
from durak_engine.hooks import HOOK_POINTS, HookBus, HookContext
from durak_engine.state import AttackCard, GameState, Pair, check_conservation

SUIT = {"C": Suit.CLUBS, "D": Suit.DIAMONDS, "H": Suit.HEARTS, "S": Suit.SPADES}
RANK = {
    "2": Rank.R2, "3": Rank.R3, "4": Rank.R4, "5": Rank.R5, "6": Rank.R6,
    "7": Rank.R7, "8": Rank.R8, "9": Rank.R9, "10": Rank.R10, "J": Rank.RJ,
    "Q": Rank.RQ, "K": Rank.RK, "A": Rank.RA,
}


def C(label: str) -> Card:
    return Card(SUIT[label[-1]], RANK[label[:-1]])


def state(hands, trump=Suit.CLUBS, attacker=0, defender=1, deck=(), n=None):
    n = n if n is not None else len(hands)
    hands = [list(h) for h in hands]
    deck = list(deck)
    total = sum(len(h) for h in hands) + len(deck)
    return GameState(
        seed=0,
        n_players=n,
        total_cards=total,
        hands=hands,
        deck=deck,
        trump_suit=trump,
        attacker=attacker,
        defender=defender,
    )


# -- comparators (T-06.1.1, T-06.2.1) -----------------------------------


def test_same_suit_higher_rank_beats():
    assert defence.can_beat(C("5H"), C("9H"), Suit.CLUBS) is True
    assert defence.can_beat(C("5H"), C("4H"), Suit.CLUBS) is False
    assert defence.can_beat(C("5C"), C("9C"), Suit.CLUBS) is True  # trump vs trump


def test_any_trump_beats_any_plain():
    # T-06.2.1: any trump beats any non-trump card, whatever the rank.
    # (Was "the same rank only" until the E-04 rules fix; that was not durak.)
    assert defence.can_beat(C("5H"), C("5C"), Suit.CLUBS) is True
    assert defence.can_beat(C("5H"), C("9C"), Suit.CLUBS) is True
    assert defence.can_beat(C("KH"), C("AC"), Suit.CLUBS) is True
    assert defence.can_beat(C("6H"), C("6C"), Suit.CLUBS) is True


def test_trump_beats_trump_by_rank_only():
    assert defence.can_beat(C("5C"), C("9C"), Suit.CLUBS) is True
    assert defence.can_beat(C("9C"), C("5C"), Suit.CLUBS) is False
    assert defence.can_beat(C("AC"), C("KC"), Suit.CLUBS) is False


def test_plain_cannot_beat_trump_and_cross_suit_never():
    assert defence.can_beat(C("5C"), C("9H"), Suit.CLUBS) is False  # plain vs trump
    assert defence.can_beat(C("5H"), C("5D"), Suit.CLUBS) is False  # different suit
    assert defence.can_beat(C("AC"), C("KC"), Suit.CLUBS) is False  # ace not above king


# -- roles, seat distance, cap (T-04.2.1, T-04.3.1, T-04.6.x) -----------


def test_next_holder_skips_empty_hands():
    st = state([[C("5H")], [], [], [C("6C")]])
    assert roles.next_holder_after(st, 0) == 3
    assert roles.next_holder_after(st, 3) == 0
    # A full circle with no holder found returns None.
    st.hands[0] = []
    st.hands[3] = []
    assert roles.next_holder_after(st, 1) is None


def test_seat_distance_over_holders():
    st = state([[C("5H")], [], [C("6C")], [C("7C")]])
    # Holders are 0, 2, 3: distance 0 -> 2 counts one holder step (T-04.6.2).
    assert roles.seat_distance_over_holders(st, 0, 2) == 1
    assert roles.seat_distance_over_holders(st, 2, 3) == 1
    assert roles.seat_distance_over_holders(st, 0, 0) == 0


def test_resolve_next_roles_skips_empty_defender():
    st = state([[C("5H")], [], [C("6C")], [C("7C")]], attacker=0, defender=1)
    roles.resolve_next_roles(st)
    # Defender 1 is empty: the next holder clockwise (2) leads, 3 defends.
    assert st.attacker == 2 and st.defender == 3


def test_compute_cap_is_defender_hand_size():
    st = state([[C("5H")], [C("6C"), C("7C"), C("8C")]])
    assert roles.compute_cap(st) == 3


# -- conservation (T-04.1.2) ---------------------------------------------


def test_conservation_passes_on_clean_state():
    st = state([[C("5H")], [C("6C")]], deck=[C("7C"), C("8C")])
    st.discard = [C("9C")]
    st.total_cards += 1
    check_conservation(st)


def test_conservation_detects_lost_card():
    st = state([[C("5H")], [C("6C")]], deck=[C("7C")])
    st.deck = []  # one card lost
    with pytest.raises(AssertionError):
        check_conservation(st)


def test_conservation_detects_duplicate():
    st = state([[C("5H"), C("5H")], [C("6C")]])
    with pytest.raises(AssertionError):
        check_conservation(st)


# -- pile-on eligibility (T-05.4.x, T-05.5.1, T-05.6.1) ------------------


def test_eligible_throwins_five_player_example():
    # The plan's N=5 example (1,3,4,5) one-based is [0, 2, 3, 4] (S-05.6).
    st = state([[C("5H")] for _ in range(5)], attacker=0, defender=1)
    st.lead_attacker = 0
    assert roles.eligible_throwins(st) == [0, 2, 3, 4]


def test_eligible_excludes_defender_and_empty_hands():
    st = state([[C("5H")], [], [C("6C")], [C("7C")], [C("8C")]], attacker=0, defender=2)
    st.lead_attacker = 0
    queue = roles.eligible_throwins(st)
    assert 2 not in queue  # the defender never adds (T-05.5.1)
    assert 1 not in queue  # empty hands cannot add


def test_eligible_order_is_clockwise_from_attacker():
    st = state([[C("5H")] for _ in range(5)], attacker=3, defender=4)
    st.lead_attacker = 3
    queue = roles.eligible_throwins(st)
    assert queue == sorted(queue, key=lambda s: (s - 3) % 5)


# -- pairing, take, discard (T-06.3.1, T-06.5.1, T-06.6.2) ---------------


def test_pairing_table_tracks_played_by():
    st = state([[C("5H")], [C("6C")], [C("9H")]])
    st.pairs = [
        Pair(AttackCard(C("5H"), 0), C("9H"), 2),
        Pair(AttackCard(C("6C"), 0)),
    ]
    table = defence.pairing_table(st)
    assert table == [(C("5H"), 0, C("9H"), 2), (C("6C"), 0, None, None)]
    assert defence.undefended_targets(st) == [1]
    assert defence.all_defended(st) is False


def test_take_all_moves_everything_to_taker():
    st = state([[C("5H")], [C("6C")], [C("9H")]])
    st.pairs = [
        Pair(AttackCard(C("5H"), 0), C("9H"), 2),
        Pair(AttackCard(C("6C"), 1)),
    ]
    count = defence.take_all(st, 1)
    assert count == 3
    assert set(st.hands[1]) == {C("5H"), C("9H"), C("6C")}
    assert st.pairs == []


def test_discard_beaten_returns_excess_to_owners():
    st = state([[C("5H")], [], [C("9H")]])
    st.pairs = [
        Pair(AttackCard(C("5H"), 0), C("9H"), 2),  # beaten -> discard
        Pair(AttackCard(C("6C"), 1)),  # undefended -> back to seat 1
    ]
    returned = defence.discard_beaten(st)
    assert returned == 1
    assert st.hands[1] == [C("6C")]
    assert C("5H") in st.discard and C("9H") in st.discard
    assert st.pairs == []


def test_discard_beaten_without_excess():
    st = state([[C("5H")], [C("6C")]])
    st.pairs = [Pair(AttackCard(C("5H"), 0), C("9H"), 1)]
    assert defence.discard_beaten(st) == 0
    assert st.discard == [C("5H"), C("9H")]
    # The table is cleared; the hands keep whatever they held.
    assert st.pairs == []
    assert st.hands[0] == [C("5H")]


# -- knowledge (T-31.1.1) -------------------------------------------------


def test_knowledge_show_sync_and_forget():
    st = state([[C("5H"), C("6C")], [C("9H")], [C("7C")]])
    knowledge.init_knowledge(st)
    assert knowledge.show(st, 0, C("9H"), 1) is True
    assert knowledge.known_cards(st, 0) == {C("9H"): 1}
    assert knowledge.show(st, 0, C("9H"), 0) is False  # cannot know your own
    # The card moves to seat 2: knowledge re-points (T-31.1.1).
    st.hands[1].remove(C("9H"))
    st.hands[2].append(C("9H"))
    knowledge.sync_knowledge(st)
    assert knowledge.known_cards(st, 0) == {C("9H"): 2}
    # The card is played: knowledge forgets it.
    st.hands[2].remove(C("9H"))
    st.discard.append(C("9H"))
    knowledge.sync_knowledge(st)
    assert knowledge.known_cards(st, 0) == {}


def test_knowledge_show_hand_and_trumps():
    st = state([[C("5H")], [C("9H"), C("9C"), C("7D")]], trump=Suit.CLUBS)
    knowledge.init_knowledge(st)
    knowledge.show_trumps_in(st, 0, 1)
    assert set(knowledge.known_cards(st, 0)) == {C("9C")}
    knowledge.show_hand(st, 0, 1)
    assert len(knowledge.known_cards(st, 0)) == 3


def test_lowest_card_plain_before_trumps():
    st = state([[C("5H"), C("9C")]], trump=Suit.CLUBS)
    assert knowledge.lowest_card(st, 0) == C("5H")


# -- hook bus (S-18.2 groundwork, T-31.2.1 hook points) -------------------


def test_hook_bus_fires_in_priority_order():
    bus = HookBus()
    calls: list[str] = []
    bus.register("turn_start", lambda ctx, **kw: calls.append("low"), priority=1)
    bus.register("turn_start", lambda ctx, **kw: calls.append("high"), priority=-1)
    ctx = HookContext(game=object())
    bus.fire("turn_start", ctx)
    assert calls == ["high", "low"]
    assert ctx.fired == ["turn_start"]


def test_hook_bus_rejects_unknown_point():
    bus = HookBus()
    with pytest.raises(ValueError):
        bus.register("not_a_hook", lambda ctx: None)
    assert "match_start" in HOOK_POINTS and "hand_changed" in HOOK_POINTS