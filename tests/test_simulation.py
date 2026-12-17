"""S-08.4 full-game random simulation gate (T-08.4.1 to T-08.4.3).

Project decision: 10 seeded games for each of 2, 4 and 8 players (instead of
10,000 for each of 2..8). The CLI runs any size: python tools/simulate.py.
"""

from durak_engine.sim import format_report, run_batch, run_random_game


def test_driver_plays_complete_games_without_exceptions():
    for n in (2, 4, 8):
        for seed in range(10):
            report = run_random_game(n, seed)
            assert report.ok, report.problems
            assert report.durak is not None and 0 <= report.durak < n


def test_a_corrupted_game_is_flagged_at_the_step_it_breaks():
    def drop_a_card(step, state):
        if step == 25:
            for hand in state.hands:
                if hand:
                    hand.pop()
                    return
    report = run_random_game(4, seed=1, tamper=drop_a_card)
    assert len(report.problems) == 1 and report.problems[0].startswith("step 25: cards not conserved")


def test_action_limit_is_enforced():
    report = run_random_game(4, seed=1, max_actions=50)
    assert report.problems == ["action limit of 50 reached"]


def test_batch_report_lists_ten_games_each_with_zero_failures():
    batch = run_batch((2, 4, 8), games=10)
    assert {n: len(r) for n, r in batch.items()} == {2: 10, 4: 10, 8: 10}
    assert all(r.ok for reports in batch.values() for r in reports)
    text = format_report(batch)
    for n in (2, 4, 8):
        assert any(line.split()[:3] == [str(n), "10", "0"] for line in text.splitlines())
