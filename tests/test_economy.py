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