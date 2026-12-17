"""A shared corpus of real mid-game states from seeded random games.

Per the project decision, games are 10 seeded games for each of 2, 4 and 8
players; states are sampled evenly from them. Built once per test session.
"""

import random
from functools import lru_cache

from durak_engine.game import Game
from durak_engine.sim import random_bot_action
from durak_engine.state import from_dict, to_dict

PLAYER_COUNTS = (2, 4, 8)
GAMES_PER_COUNT = 10


@lru_cache(maxsize=None)
def seeded_games() -> tuple:
    """(players, seed, action log, list of state snapshots after each action)."""
    games = []
    for n in PLAYER_COUNTS:
        for seed in range(GAMES_PER_COUNT):
            game, rng, counts = Game(n, seed), random.Random(seed), {}
            snapshots = [to_dict(game.state)]
            while not game.over:
                game.play(random_bot_action(game.state, rng, counts))
                snapshots.append(to_dict(game.state))
            games.append((n, seed, tuple(game.log), tuple(snapshots)))
    return tuple(games)


def state_corpus(size: int = 1000) -> list:
    """`size` mid-game (non-terminal) states sampled evenly across the seeded games."""
    pool = [snap for _, _, _, snaps in seeded_games() for snap in snaps[:-1]]   # drop final states
    step = max(1, len(pool) // size)
    return [from_dict(snap) for snap in pool[::step][:size]]
