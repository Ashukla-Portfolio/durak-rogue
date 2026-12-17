"""S-08.1 legal-action generator: T-08.1.1 enumerator and T-08.1.2 brute-force cross-check.

Brute force (project decision): every combination of cards for hands of 10 or
fewer, combinations of up to 3 cards for larger hands. Subsets are tried in
full for the seat to act; other seats get single cards (they are rejected on
turn order before cards matter).
"""

from itertools import combinations

from durak_engine import actions as A
from durak_engine.legal import AttackOption, TransferOption, expand, legal_options, option_allows
from durak_engine.rules import validate
from tests.corpus import state_corpus

FULL_ENUMERATION_LIMIT = 10
LARGE_HAND_MAX_SIZE = 3


def subsets(hand, full: bool):
    top = len(hand) if full and len(hand) <= FULL_ENUMERATION_LIMIT else (LARGE_HAND_MAX_SIZE if full else 1)
    for size in range(1, top + 1):
        yield from combinations(hand, size)


def candidates(state):
    """Every action worth trying, legal or not."""
    for seat in range(state.players):
        hand = state.hands[seat]
        yield A.Pass(seat)
        yield A.Take(seat)
        for card in hand:
            yield A.Reveal(seat, card)
            for target in range(len(state.table) + 1):          # includes one bad index
                yield A.Defend(seat, card, target)
        for cards in subsets(hand, full=(seat == state.to_act)):
            yield A.Attack(seat, cards)
            yield A.Transfer(seat, cards)


def generated(options, action) -> bool:
    return any(option_allows(o, action) for o in options)


def test_enumerator_is_non_empty_for_every_state_in_the_corpus():
    corpus = state_corpus(1000)
    assert len(corpus) == 1000
    assert all(legal_options(state) for state in corpus)


def test_brute_force_finds_zero_mismatches():
    mismatches, checked = [], 0
    for state in state_corpus(1000):
        options = legal_options(state)
        # Every generated choice (pools up to 3 cards) must be accepted...
        for option in options:
            for action in expand(option, max_size=LARGE_HAND_MAX_SIZE):
                if validate(state, action) is not None:
                    mismatches.append(("generated but rejected", action))
        # ...and every accepted brute-force action must have been generated.
        for action in candidates(state):
            accepted = validate(state, action) is None
            if accepted != generated(options, action):
                mismatches.append(("accepted" if accepted else "rejected", action))
            checked += 1
    assert mismatches == []
    assert checked > 100_000


def test_offers_list_add_and_pass():
    for state in state_corpus(1000):
        if state.phase == "offer":
            options = legal_options(state)
            assert A.Pass(state.to_act) in options
            assert all(isinstance(o, (A.Pass, AttackOption)) for o in options)
        if state.phase == "defend":
            assert A.Take(state.to_act) in legal_options(state)
            assert not any(isinstance(o, AttackOption) for o in legal_options(state))
    assert TransferOption  # (imported for readers: transfers are listed as pools)
