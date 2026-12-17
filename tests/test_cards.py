"""F-03 cards and decks: T-03.1.1, T-03.1.2, T-03.1.3 (S-03.1)."""

import random
from collections import Counter
from itertools import combinations

import pytest

from durak_engine.cards import RANK_NAMES, Card, build_deck, parse_card, shuffled


# --- T-03.1.1 card, suit and rank model ---------------------------------------

def test_all_13_ranks_are_ordered_2_to_ace():
    names = [RANK_NAMES[r] for r in sorted(RANK_NAMES)]
    assert names == ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
    for low, high in combinations(sorted(RANK_NAMES), 2):   # every pair
        assert low < high


def test_nine_to_ace_deck_keeps_the_same_relative_order():
    ranks = sorted({c.rank for c in build_deck(2)})
    assert [RANK_NAMES[r] for r in ranks] == ["9", "10", "J", "Q", "K", "A"]


def test_parse_and_print_round_trip():
    for text in ("2S", "10H", "QD", "AC", "7S#2"):
        assert str(parse_card(text)) == text
    assert parse_card("10H") == Card(10, "H")
    with pytest.raises(ValueError):
        parse_card("1X")


# --- T-03.1.2 deck builder by player count (S-03.1) -------------------------

def test_deck_sizes_for_each_player_count():
    assert [len(build_deck(n)) for n in range(2, 9)] == [24, 52, 52, 104, 104, 104, 104]


def test_two_deck_games_hold_each_card_exactly_twice():
    for n in range(5, 9):
        deck = build_deck(n)
        counts = Counter((c.rank, c.suit) for c in deck)
        assert len(counts) == 52 and set(counts.values()) == {2}
        assert len(set(deck)) == 104          # the two copies are still distinct cards


def test_out_of_range_player_counts_are_rejected():
    for n in (1, 9):
        with pytest.raises(ValueError):
            build_deck(n)


# --- T-03.1.3 seeded shuffle -------------------------------------------------

def test_same_seed_same_order_100_of_100():
    deck = build_deck(4)
    first = shuffled(deck, random.Random(1234))
    assert all(shuffled(deck, random.Random(1234)) == first for _ in range(100))


def test_different_seeds_give_different_orders():
    deck = build_deck(4)
    assert shuffled(deck, random.Random(1)) != shuffled(deck, random.Random(2))
