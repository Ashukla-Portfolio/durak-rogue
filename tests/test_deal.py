"""F-03 setup: S-03.2 deal, S-03.3 trump, S-03.4 first-player draw, S-03.5 ties."""

import random
from collections import Counter

from durak_engine.cards import Card, build_deck, parse_card
from durak_engine.deal import deal, draw_for_first_player, flip_trump, prepare

PLAYER_COUNTS = range(2, 9)
EXPECTED_DECK_LEFT = {2: 12, 3: 34, 4: 28, 5: 74, 6: 68, 7: 62, 8: 56}


def cards(*texts):
    return [parse_card(t) for t in texts]


# --- S-03.2 / T-03.2.1 round-robin dealer --------------------------------------

def test_deal_gives_six_each_and_leaves_the_right_deck_size():
    for n in PLAYER_COUNTS:
        setup = prepare(n, random.Random(n))
        assert all(len(h) == 6 for h in setup["hands"])
        assert len(setup["deck"]) == len(build_deck(n)) - 6 * n == EXPECTED_DECK_LEFT[n]


def test_cards_are_dealt_one_at_a_time_in_seat_order_from_first_player():
    deck = list(reversed(build_deck(3)[:18]))   # top of deck = last element
    expected_order = list(reversed(deck))       # the order cards come off the top
    hands = deal(3, deck, first=1)
    # Seat 1 gets the 1st card, seat 2 the 2nd, seat 0 the 3rd, seat 1 the 4th ...
    assert hands[1][0] == expected_order[0]
    assert hands[2][0] == expected_order[1]
    assert hands[0][0] == expected_order[2]
    assert hands[1][1] == expected_order[3]


# --- S-03.3 / T-03.3.1 trump designation --------------------------------------

def test_flipped_card_goes_to_bottom_and_deck_size_is_unchanged():
    deck = cards("2S", "3S", "4S", "QH")        # QH on top
    trump = flip_trump(deck)
    assert trump == parse_card("QH") and deck[0] == trump and len(deck) == 4


def test_flipped_card_is_the_last_card_drawn_in_100_seeded_games():
    for seed in range(100):
        setup = prepare(4, random.Random(seed))
        deck, trump_card = setup["deck"], setup["trump_card"]
        last_drawn = None
        while deck:
            last_drawn = deck.pop()
        assert last_drawn == trump_card            # drawn last
        assert trump_card.suit == setup["trump_card"].suit


# --- S-03.4 / T-03.4.1 first-player draw --------------------------------------

def test_highest_rank_starts():
    deck = cards("2S", "AD", "9C", "5H")         # top is 5H: seat0=5H, seat1=9C, seat2=AD
    first, rounds = draw_for_first_player(3, deck, random.Random(0))
    assert first == 2 and len(rounds) == 1


def test_full_deck_is_restored_after_the_draw_for_every_player_count():
    for n in PLAYER_COUNTS:
        setup = prepare(n, random.Random(7))
        everything = [c for h in setup["hands"] for c in h] + setup["deck"]
        assert Counter(everything) == Counter(build_deck(n))   # no card missing


# --- S-03.5 / T-03.5.1, T-03.5.2 ties -----------------------------------------

def test_only_tied_players_draw_again():
    # Round 1 (top first): seat0 KS, seat1 3D, seat2 KH, seat3 4C -> seats 0 and 2 tie at K.
    # Round 2: seat0 5S, seat2 9D -> seat 2 wins.
    deck = cards("9D", "5S", "4C", "KH", "3D", "KS")
    first, rounds = draw_for_first_player(4, deck, random.Random(0))
    assert first == 2
    assert set(rounds[1]) == {0, 2}                     # exactly the tied two drew again
    assert rounds[0][1] == parse_card("3D") and rounds[0][3] == parse_card("4C")  # others unchanged


def test_ties_terminate_with_one_first_player_in_1000_two_player_draws():
    tied_games = 0
    for seed in range(1000):
        rng = random.Random(seed)
        deck = build_deck(2)
        rng.shuffle(deck)
        first, rounds = draw_for_first_player(2, deck, rng)
        assert first in (0, 1)
        tied_games += len(rounds) > 1
    assert tied_games > 0                                # ties really were exercised


def test_running_out_of_cards_reshuffles_earlier_draws():
    # Round 1: 9H vs 9S tie, leaving one card - too few for two players, so the
    # earlier draws go back in and a later round settles it.
    deck = [Card(10, "D"), Card(9, "S"), Card(9, "H")]
    first, rounds = draw_for_first_player(2, deck, random.Random(3))
    assert first in (0, 1) and len(rounds) >= 2
    for draws in rounds:                      # no card is drawn twice in one round
        assert len(set(draws.values())) == len(draws)
