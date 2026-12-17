"""S-08.2 event log and replay (T-08.2.1, T-08.2.2)."""

from durak_engine import actions as A
from durak_engine.actions import action_from_dict, action_to_dict
from durak_engine.game import Game
from tests.corpus import seeded_games


def test_log_holds_each_accepted_action_once_in_order_and_skips_rejections():
    game = Game(3, seed=5)
    attacker = game.to_act
    bad = A.Pass(attacker)                                  # cannot pass when opening
    assert game.try_play(bad) == A.NOT_YOUR_TURN
    opener = A.Attack(attacker, (game.state.hands[attacker][0],))
    game.play(opener)
    assert game.log == [opener]


def test_replaying_seed_and_log_reproduces_the_same_hash():
    games = seeded_games()                                  # 10 seeded games for 2, 4 and 8 players
    assert len(games) == 30
    for players, seed, log, _ in games:
        original = Game.replay(players, seed, log)
        # Round-trip the log through JSON too, as a saved replay would be.
        stored = [action_to_dict(a) for a in log]
        again = Game.replay(players, seed, [action_from_dict(d) for d in stored])
        assert again.hash() == original.hash()
        assert again.over and again.durak == original.durak
