"""E-07: rewards, economy and bank (F-19, F-22, F-37).

Engine side: the finishing order, places and victory (T-19.2.1) and the
per-seat beaten/taken counts (T-19.3.4). Meta side: chips from cards,
Deny, boss rewards, the victory offer, the shop stock and the bank
(durak_meta/economy.py, durak_meta/bank.py).
"""

from __future__ import annotations

import pytest

from durak_engine.simulate import play_random_game


# -- T-19.2.1: finishing order, places and victory ----------------------


def test_outcome_requires_a_finished_game():
    from durak_engine.game import Game

    game = Game(seed=1, n_players=2)
    with pytest.raises(ValueError):
        game.outcome


@pytest.mark.parametrize("seed", [0, 1, 2, 3, 4])
@pytest.mark.parametrize("n_players", [2, 4])
def test_outcome_places_and_victory(seed, n_players):
    game = play_random_game(seed, n_players)
    outcome = game.outcome
    st = game.state
    # The order is the engine's: seats out first, the durak last.
    assert outcome.finishing_order == tuple(st.finishing_order)
    assert outcome.durak == st.durak
    # Victory = first out (S-19.2).
    assert outcome.winner == outcome.finishing_order[0]
    assert outcome.place(outcome.winner) == 1
    # Every seat finished exactly once; places are 1..n.
    assert sorted(outcome.finishing_order) == list(range(n_players))
    places = [outcome.place(seat) for seat in range(n_players)]
    assert sorted(places) == list(range(1, n_players + 1))
    # The durak sits last (or there is no durak when everyone got out).
    if outcome.durak is not None:
        assert outcome.place(outcome.durak) == n_players


# -- T-19.3.4: cards beaten and taken per seat ---------------------------


@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("n_players", [2, 4])
def test_beaten_and_taken_counts_match_the_log(seed, n_players):
    game = play_random_game(seed, n_players)
    st = game.state
    assert len(st.beaten) == n_players
    assert len(st.taken) == n_players
    defend_events = [e for e in game.events if e["type"] == "defend"]
    take_events = [e for e in game.events if e["type"] == "take"]
    # Every defence card beats one attack for its player; every take logs
    # its card count for the taker (T-19.3.4).
    for seat in range(n_players):
        assert st.beaten[seat] == sum(1 for e in defend_events if e["seat"] == seat)
        assert st.taken[seat] == sum(
            e["count"] for e in take_events if e["seat"] == seat
        )
    # A played match beats and takes cards.
    assert sum(st.beaten) + sum(st.taken) > 0


def test_counts_start_at_zero():
    from durak_engine.game import Game

    game = Game(seed=7, n_players=4)
    assert game.state.beaten == [0, 0, 0, 0]
    assert game.state.taken == [0, 0, 0, 0]


# -- T-37.1.1: item values ------------------------------------------------


def test_item_values_match_the_spec():
    # Section 1: Common 2, Uncommon 3, Rare 5, Legendary 8 - the Deny
    # button pays the value (of the best item offered).
    from durak_meta.items import CATALOG

    expected = {"Common": 2, "Uncommon": 3, "Rare": 5, "Legendary": 8}
    for item in CATALOG.values():
        assert item.value == expected[item.rarity]


# -- T-19.3.1: chips from cards beaten and taken --------------------------


def test_chips_from_cards():
    from durak_meta.economy import chips_from_cards

    assert chips_from_cards(0, 0) == 0
    assert chips_from_cards(3, 2) == 5
    assert chips_from_cards(4, 0) == 4
    assert chips_from_cards(0, 6) == 6


@pytest.mark.parametrize("seed", [0, 1])
def test_chips_from_a_real_match(seed):
    # The engine's counts feed the chip rate directly (T-19.3.1 + T-19.3.4).
    from durak_meta.economy import chips_from_cards

    game = play_random_game(seed, 2)
    st = game.state
    chips = chips_from_cards(st.beaten[0], st.taken[0])
    assert chips == st.beaten[0] + st.taken[0]
    assert chips >= 0


# -- T-37.1.2: Deny everywhere an item is given or offered ----------------


def test_deny_pays_the_best_item():
    from durak_meta.economy import deny_payout
    from durak_meta.items import CATALOG

    common = CATALOG["peek"]  # value 2
    legendary = CATALOG["open_book"]  # value 8
    assert deny_payout([]) == 0
    assert deny_payout([common]) == 2
    assert deny_payout([common, legendary]) == 8
    assert deny_payout([legendary, common]) == 8