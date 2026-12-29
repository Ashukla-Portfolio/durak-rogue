"""Legal-action generator (S-08.1, T-08.1.1).

Enumerates every action the seat whose decision it is may take, from the
phase machine in durak_engine.game. The brute-force cross-check harness
(tests/test_legal_bruteforce.py, T-08.1.2) re-derives the same lists an
independent way over thousands of states.

There is no hard-coded ceiling on attack submissions (T-05.3.1, S-05.3):
pile-ons continue for as long as a rank in play can be matched.
"""

from __future__ import annotations

from .actions import (
    Action,
    Add,
    Defend,
    Lead,
    PassOffer,
    RevealTransfer,
    Take,
    Transfer,
    TrumpTransfer,
)
from .defence import can_beat


def legal_openings(game) -> list[Lead]:
    """Opening attacks (T-05.1.1): any non-trump card, plus whatever the
    item hooks widen to (S-05.7, T-05.7.1). Once the deck is gone the
    restriction lifts and any card may lead - without this, a table of
    trumps plus one unbeatable plain card could cycle forever. If the
    hand holds nothing else, any card may lead (fallback)."""
    st = game.state
    seat = st.attacker
    hand = st.hands[seat]
    if not st.deck:
        opts = [Lead(c) for c in hand]
    else:
        opts = [Lead(c) for c in hand if not c.is_trump(st.trump_suit)]
        if not opts:
            opts = [Lead(c) for c in hand]
    extra = game.widened_openings(seat)
    if extra:
        for c in hand:
            if c in extra and Lead(c) not in opts:
                opts.append(Lead(c))
    return opts


def legal_offers(game) -> list[Action]:
    """The current offer seat's options (T-05.2.2, T-05.6.1)."""
    st = game.state
    seat = st.offer_queue[st.offer_pos]
    opts = [Add(c) for c in st.hands[seat] if int(c.rank) in st.ranks_in_play]
    opts.append(PassOffer())
    return opts


def legal_defence(game) -> list[Action]:
    """The defender's options (T-06.4.1, F-07)."""
    st = game.state
    seat = st.defender
    opts: list[Action] = []
    if st.defended_count < st.cap:
        for target, pair in enumerate(st.pairs):
            if pair.defence is not None:
                continue
            for card in st.hands[seat]:
                if can_beat(pair.attack.card, card, st.trump_suit):
                    opts.append(Defend(card, target))
    opts.append(Take())
    # Transfers (S-07.1): only before the first defence (T-07.1.3), only on
    # a single-rank attack (T-07.5.1 refuses mixed attacks), with a
    # same-rank card in hand and a receiver holding that rank.
    if not st.has_defended and len(st.ranks_in_play) == 1:
        rank = next(iter(st.ranks_in_play))
        receivers = [
            s
            for s in range(st.n_players)
            if s != st.defender
            and s != st.lead_attacker
            and any(int(c.rank) == rank for c in st.hands[s])
        ]
        for card in st.hands[seat]:
            if int(card.rank) != rank:
                continue
            for to in receivers:
                if card.is_trump(st.trump_suit):
                    # A trump of the rank in play offers both options
                    # (T-07.2.1): discard it or reveal it (T-07.3.1).
                    opts.append(TrumpTransfer(card, to))
                    opts.append(RevealTransfer(card, to))
                else:
                    opts.append(Transfer(card, to))
    return opts


def legal_actions(game) -> list[Action]:
    st = game.state
    if st.phase == "over":
        return []
    if st.phase == "lead":
        return legal_openings(game)
    if st.phase == "offer":
        return legal_offers(game)
    if st.phase == "defend":
        return legal_defence(game)
    return []  # pragma: no cover