"""Scripted turn scenarios for the engine's phase machine (E-02).

Each test forces a small position, plays it through the real Game.apply
path (so legality validation, conservation and the event log all run)
and checks the outcome. Covers openings (T-05.1.1, T-05.7.1), pile-ons
(T-05.2.x, T-05.3.1, T-05.6.x), defence and the cap (T-06.x), transfers
and reveals (T-07.x), the draw queue (T-04.4.2), rotation (T-04.6.1) and
the end of the game (T-04.5.1).
"""

from __future__ import annotations

import pytest

from durak_engine import knowledge
from durak_engine.actions import (
    Add,
    Defend,
    Lead,
    PassOffer,
    RevealTransfer,
    Take,
    Transfer,
    TrumpTransfer,
)
from durak_engine.cards import Card, Rank, Suit
from durak_engine.game import Game
from durak_engine.hooks import HookBus
from durak_engine.state import AttackCard, Pair, check_conservation
from durak_engine.views import view_for

SUIT = {"C": Suit.CLUBS, "D": Suit.DIAMONDS, "H": Suit.HEARTS, "S": Suit.SPADES}
RANK = {
    "2": Rank.R2, "3": Rank.R3, "4": Rank.R4, "5": Rank.R5, "6": Rank.R6,
    "7": Rank.R7, "8": Rank.R8, "9": Rank.R9, "10": Rank.R10, "J": Rank.RJ,
    "Q": Rank.RQ, "K": Rank.RK, "A": Rank.RA,
}


def C(label: str) -> Card:
    return Card(SUIT[label[-1]], RANK[label[:-1]])


def force(g: Game, hands, deck=(), discard=(), trump=Suit.CLUBS, attacker=0, defender=1, total=None):
    """Force a position into a fresh game and re-check conservation."""
    st = g.state
    st.hands = [[C(label) for label in hand] for hand in hands]
    st.deck = [C(label) for label in deck]
    st.discard = [C(label) for label in discard]
    st.pairs = []
    st.attack_order = []
    st.ranks_in_play = set()
    st.revealed = []
    st.knowledge = [dict() for _ in range(st.n_players)]
    st.trump_suit = trump
    st.trump_card = None
    st.attacker = st.lead_attacker = attacker
    st.defender = defender
    st.phase = "lead"
    st.offer_queue = []
    st.offer_pos = 0
    st.cap = 0
    st.defended_count = 0
    st.has_defended = False
    st.turn_number = 1
    st.out_order = []
    st.deck_was_empty = not st.deck
    st.finished = False
    st.durak = None
    st.finishing_order = []
    if total is None:
        total = sum(len(h) for h in st.hands) + len(st.deck) + len(st.discard)
    st.total_cards = total
    knowledge.sync_knowledge(st)
    check_conservation(st)


def labels(cards) -> list[str]:
    return [str(c) for c in cards]


# -- openings (T-05.1.1, T-05.7.1) ----------------------------------------


def test_opening_is_non_trump_only_while_deck_has_cards():
    g = Game(0, 2)
    force(g, [["5H", "5C"]], deck=["7D"])
    legal = g.legal_actions()
    assert legal == [Lead(C("5H"))]


def test_all_trump_hand_falls_back_to_any_lead():
    g = Game(0, 2)
    force(g, [["5C", "9C"]], deck=["7D"])
    assert g.legal_actions() == [Lead(C("5C")), Lead(C("9C"))]


def test_deck_empty_lifts_the_trump_opening_restriction():
    g = Game(0, 2)
    force(g, [["5H", "5C"]])  # deck empty
    assert g.legal_actions() == [Lead(C("5H")), Lead(C("5C"))]


def test_item_hook_widens_openings():
    # T-05.7.1: an opening_extra handler may allow trump openings.
    bus = HookBus()
    bus.register("opening_extra", lambda ctx, seat: {C("5C")})
    g = Game(0, 2, bus)
    force(g, [["5H", "5C"]], deck=["7D"])
    legal = g.legal_actions()
    assert Lead(C("5H")) in legal and Lead(C("5C")) in legal


def test_illegal_action_is_rejected():
    g = Game(0, 2)
    force(g, [["5H", "5C"]], deck=["7D"])
    with pytest.raises(ValueError):
        g.apply(Lead(C("5C")))  # trump opening while plain cards exist


# -- pile-ons and offer rounds (T-05.2.x, T-05.3.1, T-05.6.x) -------------


def test_pile_on_requires_rank_match():
    # T-05.2.2: only cards whose rank is in play may be added.
    g = Game(0, 3)
    force(g, [["QS", "2D"], ["3H", "4H"], ["QH", "5H"]])
    g.apply(Lead(C("QS")))
    assert g.state.phase == "offer"
    assert g.state.offer_queue == [0, 2]  # attacker first, then clockwise
    seat0 = g.legal_actions()
    assert PassOffer() in seat0 and Add(C("2D")) not in seat0
    g.apply(PassOffer())
    seat2 = g.legal_actions()
    assert Add(C("QH")) in seat2
    g.apply(Add(C("QH")))
    assert g.state.ranks_in_play == {12}  # T-05.2.1 ranks tracked
    # A new round opens; the defender (seat 1) is never in the queue.
    assert g.state.offer_queue == [0, 2]
    assert 1 not in g.state.offer_queue


def test_attack_order_is_recorded():
    # T-04.4.1: the submission order of the turn is kept on the state.
    g = Game(0, 3)
    force(g, [["QS", "2D"], ["3H", "4H"], ["QH", "5H"]])
    g.apply(Lead(C("QS")))
    g.apply(PassOffer())
    g.apply(Add(C("QH")))
    assert g.state.attack_order == [(0, C("QS")), (2, C("QH"))]


def test_defence_phase_opens_with_cap():
    # T-05.6.3: the round closes into the defence phase; the cap is the
    # defender's hand size (T-04.3.1).
    g = Game(0, 3)
    force(g, [["QS", "2D"], ["3H", "4H", "5H"], ["QH"]])
    g.apply(Lead(C("QS")))
    g.apply(PassOffer())
    g.apply(PassOffer())
    assert g.state.phase == "defend"
    assert g.state.cap == 3


def test_no_hard_ceiling_on_defence_targets():
    # T-05.3.1: every undefended attack stays defensible, whatever the
    # count - there is no hard-coded ceiling in the legality layer.
    g = Game(0, 3)
    force(g, [["QS"], ["AH", "2H", "3H", "4H", "5H", "6H"], ["7H"]])
    st = g.state
    st.pairs = [Pair(AttackCard(C(f"{r}H"), 0)) for r in ("2", "3", "4", "5", "6", "7")]
    st.ranks_in_play = {2, 3, 4, 5, 6, 7}
    st.phase = "defend"
    st.cap = 6
    legal = g.legal_actions()
    defends = [a for a in legal if isinstance(a, Defend)]
    # Six attacks, six undefended targets: every target is offered.
    assert {a.target for a in defends} == set(range(6))


def test_new_round_after_each_defence_card():
    # T-05.6.2: beating a card opens a fresh offer round.
    g = Game(0, 3)
    force(g, [["QS", "2D"], ["KS", "3H"], ["QH", "4H"]], trump=Suit.CLUBS)
    g.apply(Lead(C("QS")))
    g.apply(PassOffer())
    g.apply(Add(C("QH")))
    # Round closes into defence; the defender beats the opening attack
    # with the king of the same suit. One defence below the cap (2) opens
    # a fresh round.
    assert g.state.phase == "defend"
    g.apply(Defend(C("KS"), 0))
    assert g.state.phase == "offer"
    assert g.state.offer_queue == [0, 2]


# -- success, cap and excess (T-06.4.2, T-06.6.2, T-06.7.x) ---------------


def test_success_discards_and_defender_wins_the_turn():
    g = Game(0, 2)
    force(g, [["QS", "2D"], ["KS", "3H"]], deck=["7D", "8D"], trump=Suit.CLUBS)
    g.apply(Lead(C("QS")))
    g.apply(PassOffer())
    g.apply(Defend(C("KS"), 0))  # KS (spades) beats QS - same suit, higher
    st = g.state
    assert C("QS") in st.discard and C("KS") in st.discard
    assert st.phase == "lead"  # the turn ended, the next one is ready
    assert st.turn_number == 2


def test_cap_success_returns_excess_before_drawing():
    # T-06.4.2 + T-06.6.2 + T-06.7.x: one defence against a two-card
    # attack with cap 1 succeeds; the undefended excess returns to its
    # owner before the draw queue is built.
    g = Game(0, 3)
    force(
        g,
        [["QS", "2D"], ["KS"], ["QD", "4H"]],
        deck=["7D", "8D", "9D", "10D"],
        trump=Suit.CLUBS,
    )
    g.apply(Lead(C("QS")))
    g.apply(PassOffer())  # seat 0: no second Q
    g.apply(Add(C("QD")))  # seat 2 piles on a Q
    # Round closed: two attacks, defender seat 1 holds one card (cap 1).
    assert g.state.phase == "defend" and g.state.cap == 1
    events_before = len(g.events)
    g.apply(Defend(C("KS"), 0))
    st = g.state
    # The success trigger fired at the cap: QS/KS discarded, QD returned.
    assert C("QS") in st.discard and C("KS") in st.discard
    assert C("QD") in st.hands[2], "excess must return to its owner"
    # T-06.7.2: the return is logged before the draw queue is built.
    types = [e["type"] for e in g.events[events_before:]]
    assert "return_excess" in types
    assert types.index("return_excess") < types.index("turn_start")


# -- transfers (T-07.1.x, T-07.4.1, T-07.5.1) -----------------------------


def test_same_rank_transfer_changes_roles_and_cap():
    # T-07.1.1/07.1.2: the defender passes the attack to the next holder
    # holding the rank; roles rotate and the cap recomputes (T-07.4.1).
    # The receiver is seat 3 (seat 0 is the lead attacker and cannot
    # receive); the defender holds the matching rank to pass on.
    g = Game(0, 4)
    force(
        g,
        [["QS", "2D"], ["QH"], ["3H"], ["QD", "6H"]],
        deck=["7D", "8D"],
        trump=Suit.CLUBS,  # QH is plain, so the pass is a plain transfer
    )
    g.apply(Lead(C("QS")))
    g.apply(PassOffer())
    g.apply(PassOffer())
    g.apply(PassOffer())
    assert g.state.phase == "defend"
    old_cap = g.state.cap  # 1 (seat 1's hand size)
    legal = g.legal_actions()
    assert Transfer(C("QH"), 3) in legal
    g.apply(Transfer(C("QH"), 3))
    st = g.state
    # Attack passed: the opening attacker (seat 0) stays the lead attacker,
    # the receiver (seat 3) becomes the defender.
    assert st.lead_attacker == 0 and st.defender == 3
    assert C("QH") in st.discard
    assert st.cap == 2  # seat 3 holds two cards (T-07.4.1)
    assert old_cap == 1
    assert st.phase == "defend"


def test_no_transfer_after_first_defence():
    # T-07.1.3: once the defender has played a defence, passing is gone.
    g = Game(0, 3)
    force(
        g,
        [["QS", "2D"], ["KS", "3H"], ["QH", "4H"]],
        deck=["7D"],
        trump=Suit.CLUBS,
    )
    g.apply(Lead(C("QS")))
    g.apply(PassOffer())  # seat 0
    g.apply(Add(C("QH")))  # seat 2 piles on; the round closes into defence
    assert g.state.phase == "defend" and g.state.cap == 2
    g.apply(Defend(C("KS"), 0))  # KS beats QS; one defence, cap 2 -> round reopens
    assert g.state.phase == "offer"
    g.apply(PassOffer())
    g.apply(PassOffer())
    # Now the defender has defended: no transfer may be offered (T-07.1.3).
    legal = g.legal_actions()
    assert not any(isinstance(a, (Transfer, TrumpTransfer, RevealTransfer)) for a in legal)


def test_mixed_attack_cannot_be_passed():
    # T-07.5.1: passing is refused on a mixed-rank attack.
    g = Game(0, 3)
    force(g, [["QS", "2D"], ["QH"], ["QD", "3H"]], deck=["7D"], trump=Suit.CLUBS)
    st = g.state
    from durak_engine.state import AttackCard as AC

    st.pairs = [
        Pair(AC(C("QS"), 0)),
        Pair(AC(C("3H"), 0)),
    ]
    st.ranks_in_play = {12, 3}
    st.phase = "defend"
    st.cap = 1
    legal = g.legal_actions()
    assert not any(isinstance(a, (Transfer, TrumpTransfer, RevealTransfer)) for a in legal)
    assert Take() in legal


# -- reveals (T-07.3.x) ----------------------------------------------------


def test_reveal_transfer_discards_to_revealed_and_back_at_turn_end():
    # T-07.3.1/07.3.2: a trump of the rank in play may be revealed to
    # transfer; it sits in the revealed list until the turn ends. The
    # receiver is seat 2 (seat 0 is the lead attacker and cannot receive).
    g = Game(0, 3)
    force(
        g,
        [["QS", "2D"], ["QC"], ["QD", "3H"]],
        deck=["7D", "8D"],
        trump=Suit.CLUBS,
    )
    g.apply(Lead(C("QS")))
    g.apply(PassOffer())
    g.apply(PassOffer())
    assert g.state.phase == "defend"
    legal = g.legal_actions()
    assert RevealTransfer(C("QC"), 2) in legal  # T-07.2.1 both options
    g.apply(RevealTransfer(C("QC"), 2))
    st = g.state
    assert (C("QC"), 1) in st.revealed
    assert C("QC") not in st.discard
    assert st.defender == 2  # passed to the next holder of a Q
    # The revealed card leaves the table at the end of the turn.
    # Drive the turn to its end: the new defender (seat 2) takes.
    g.apply(Take())
    assert C("QC") in st.discard
    assert st.revealed == []


# -- draw queue and rotation (T-04.4.2, T-04.6.1) ---------------------------


def test_draw_queue_order_and_refill():
    # T-04.4.2: the defender draws first, then clockwise from the
    # attacker; the attacker draws last.
    g = Game(0, 3)
    deck = ["7D", "8D", "9D", "10D", "JD", "QD", "KD", "AD", "7H", "8H", "9H"]
    force(g, [["QS", "2D"], ["KS", "3H"], ["4H"]], deck=deck, trump=Suit.CLUBS)
    g.apply(Lead(C("QS")))
    g.apply(PassOffer())
    g.apply(PassOffer())
    g.apply(Defend(C("KS"), 0))
    st = g.state
    draws = [e["seat"] for e in g.events if e["type"] == "draw"]
    # Defender seat 1 draws first (5 cards to reach 6), then seat 2 (5),
    # then the attacker seat 0 (1, deck exhausted).
    assert draws == [1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 0]
    assert len(st.deck) == 0


def test_empty_handed_seats_are_out_and_skipped():
    # T-04.6.1: with the deck gone, emptied seats drop out of the rotation.
    g = Game(0, 3)
    force(g, [["QS"], ["KS"], ["4H"]], trump=Suit.CLUBS)
    g.apply(Lead(C("QS")))
    g.apply(PassOffer())
    g.apply(PassOffer())
    g.apply(Defend(C("KS"), 0))
    st = g.state
    # Seat 0 emptied its hand and the deck is gone: seat 0 is out and the
    # game ends with seat 2 as the durak.
    assert st.finished
    assert st.durak == 2
    assert 0 in st.out_order
    assert st.finishing_order[-1] == st.durak


# -- views (T-08.3.1, T-08.3.2) ----------------------------------------------


def test_view_hides_hidden_hands_and_shows_own():
    g = Game(0, 2)
    force(g, [["QS", "2D"], ["AH", "3H"]], deck=["7D"], trump=Suit.SPADES)
    v = view_for(g, 0)
    assert C("QS") in v.hand
    assert C("AH") not in v.hand and C("3H") not in v.hand
    assert v.trump_suit is not None
    assert len(v.hand) == 2
    # Leak test: no seat ever sees another seat's full hand.
    for seat in (0, 1):
        view = view_for(g, seat)
        others = set(range(g.state.n_players)) - {seat}
        for other in others:
            hidden = set(g.state.hands[other])
            assert not hidden.issubset(set(view.hand))