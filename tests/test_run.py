"""E-05 run and encounter structure (pure Python): S-16.1, S-16.2, S-17.1 to S-17.3.

Run-loop volume checks use scripted outcomes (they test run bookkeeping, not
durak games). 10 seeded runs are also played as real AI games end to end.
"""

import ast
import random
from pathlib import Path

import pytest

from durak_ai.agents import HeuristicAgent
from durak_ai.match import play_match
from durak_run import run as run_module
from durak_run.run import ACTIVE, ENDED, PLAYER_SEAT, Run, RunError
from durak_run.schedule import OPPONENT_SCHEDULE, make_encounter, opponents_for

RUN_SOURCE = Path(run_module.__file__)


# --- S-16.1 / T-16.1.1 seeded run ---------------------------------------------------------

def test_same_seed_gives_identical_random_streams_for_1000_draws_in_100_seeds():
    for seed in range(100):
        a, b = Run(seed), Run(seed)
        assert [a.rng.random() for _ in range(1000)] == [b.rng.random() for _ in range(1000)]
        assert a.seed == seed


def test_same_seed_gives_the_same_encounters():
    a, b = Run(42), Run(42)
    for _ in range(10):
        assert a.start_encounter() == b.start_encounter()
        a.finish_encounter(False)
        b.finish_encounter(False)


# --- S-16.2 / T-16.2.1, T-16.2.2 encounter loop and termination -----------------------------------

def test_surviving_starts_the_next_encounter():
    run = Run(1)
    first = run.start_encounter()
    run.finish_encounter(player_was_durak=False)
    second = run.start_encounter()
    assert (first.number, second.number, run.score, run.state) == (1, 2, 1, ACTIVE)


def test_becoming_durak_ends_the_run_and_blocks_new_encounters():
    run = Run(1)
    run.start_encounter()
    run.finish_encounter(player_was_durak=True)
    assert run.state == ENDED
    with pytest.raises(RunError, match="has ended"):
        run.start_encounter()


def test_100_scripted_runs_end_exactly_when_the_player_is_durak():
    rng = random.Random(0)
    for seed in range(100):
        run = Run(seed)
        durak_at = rng.randint(1, 30)
        for number in range(1, 40):
            run.start_encounter()
            run.finish_encounter(player_was_durak=(number == durak_at))
            if run.state == ENDED:
                break
        assert run.state == ENDED and len(run.history) == durak_at
        assert run.score == durak_at - 1                      # durak in encounter k scores k - 1


def test_a_run_where_the_player_is_never_durak_is_active_after_500_encounters():
    run = Run(3)
    for _ in range(500):
        run.start_encounter()
        run.finish_encounter(player_was_durak=False)
    assert run.state == ACTIVE and run.score == 500


def test_ten_seeded_runs_played_as_real_games():
    for seed in range(10):
        run = Run(seed)
        while run.state == ACTIVE:
            enc = run.start_encounter()
            agents = [HeuristicAgent(enc.seed + s) for s in range(enc.players)]
            game = play_match(enc.players, enc.seed, agents)
            run.finish_encounter(player_was_durak=(game.durak == PLAYER_SEAT))
            assert len(run.history) < 500
        assert run.history[-1].player_was_durak and run.score == len(run.history) - 1


# --- S-17.1 / T-17.1.1 opponent bounds and decks --------------------------------------------

def test_1000_generated_encounters_have_1_to_7_opponents_and_the_right_deck():
    run = Run(7)
    sizes = {2: 24, 3: 52, 4: 52, 5: 104, 6: 104, 7: 104, 8: 104}
    for _ in range(1000):
        enc = run.start_encounter()
        assert 1 <= enc.opponents <= 7
        assert enc.deck_size == sizes[enc.players]
        run.finish_encounter(False)


def test_out_of_range_opponent_counts_are_rejected():
    for bad in (0, 8):
        with pytest.raises(ValueError):
            make_encounter(1, bad, seed=1)


# --- S-17.2 / T-17.2.1, T-17.2.2 schedule ----------------------------------------------------

def test_schedule_matches_the_formula_for_encounters_1_to_40():
    run = Run(9)
    for k in range(1, 41):
        enc = run.start_encounter()
        assert enc.opponents == min(7, 1 + (k - 1) // 2) == opponents_for(k)
        run.finish_encounter(False)


def test_changing_one_schedule_entry_changes_exactly_that_encounter():
    changed = list(OPPONENT_SCHEDULE)
    changed[4] = 7                                             # encounter 5
    for k in range(1, 41):
        same = opponents_for(k) == opponents_for(k, tuple(changed))
        assert same == (k != 5), k


# --- S-17.3 / T-17.3.1 the only way into ENDED ------------------------------------------------

def test_static_search_finds_exactly_one_transition_into_ended():
    tree = ast.parse(RUN_SOURCE.read_text(encoding="utf-8"))
    transitions = [node for node in ast.walk(tree)
                   if isinstance(node, (ast.Assign, ast.AnnAssign))
                   and isinstance(node.value, ast.Name) and node.value.id == "ENDED"]
    assert len(transitions) == 1
    # ...and it is reached only through finish_encounter with player_was_durak=True.
    assert "if player_was_durak:\n            self._end()" in RUN_SOURCE.read_text(encoding="utf-8")
