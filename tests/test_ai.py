"""E-03 opponent AI in the test suite: F-09 framework and F-10 heuristic behaviour.

Volume per project decision: 10 seeded games per check (2, 4, 8 players; the
pile-on eligibility checks use six-player games, where eligibility matters).
The 1,000-game durak-rate benchmarks live in tools/benchmark.py.
"""

import inspect
from pathlib import Path

import pytest

from durak_engine import actions as A
from durak_engine.cards import Card, parse_card
from durak_engine.game import Game
from durak_engine.legal import option_allows
from durak_engine.state import DEFEND, OFFER, OPEN
from durak_engine.views import SeatView, view_for
from durak_ai.agents import HeuristicAgent, RandomAgent
from durak_ai.benchmark import random_seat_rates, test_agent_rate
from durak_ai.match import (AIController, HumanController, IllegalAgentAction, Match, StallError,
                            play_match)
from tests.corpus import state_corpus
from tests.turn_helpers import make

AGENTS_SOURCE = Path(__file__).resolve().parent.parent / "durak_ai" / "agents.py"


def legal_for(state):
    from durak_engine.legal import legal_options
    return legal_options(state)


def is_legal(state, action) -> bool:
    return any(option_allows(o, action) for o in legal_for(state))


# --- S-09.1 agent interface ---------------------------------------------------------------

def test_agent_interface_takes_a_view_and_an_action_list_only():
    for cls in (RandomAgent, HeuristicAgent):
        assert list(inspect.signature(cls.act).parameters) == ["self", "view", "legal"]


def test_agents_never_touch_the_full_game_state():
    source = AGENTS_SOURCE.read_text(encoding="utf-8")
    for forbidden in ("GameState", ".hands", ".deck[", "from_dict", "new_game"):
        assert forbidden not in source, forbidden
    assert "hands" not in {f.name for f in SeatView.__dataclass_fields__.values()}


def test_runner_halts_an_illegal_agent_with_a_named_error():
    class Cheater:
        def act(self, view, legal):
            return A.Take(view.seat)                 # never legal when opening
    with pytest.raises(IllegalAgentAction, match="illegal action"):
        play_match(3, 1, [Cheater(), Cheater(), Cheater()])


def test_random_agents_make_no_illegal_returns_in_30_seeded_games():
    for n in (2, 4, 8):
        for seed in range(10):
            game = play_match(n, seed, [RandomAgent(seed * 10 + s) for s in range(n)])
            assert game.over                            # IllegalAgentAction would have been raised


# --- S-09.2 / T-09.2.1 seat controllers ---------------------------------------------------

def test_human_fed_and_ai_fed_runs_with_the_same_actions_give_the_same_hash():
    ai_game = play_match(4, 7, [HeuristicAgent(s) for s in range(4)])
    humans = [HumanController() for _ in range(4)]
    match = Match(Game(4, 7), humans)
    for action in ai_game.log:
        humans[action.seat].submit(action)
    match.run()
    assert match.game.hash() == ai_game.hash()


def test_a_seat_can_be_bound_to_human_or_ai_and_the_match_waits_for_the_human():
    human = HumanController()
    game = Game(3, 2)
    controllers = [AIController(RandomAgent(s)) for s in range(3)]
    controllers[game.to_act] = human                     # the human opens
    match = Match(game, controllers)
    match.run()
    assert match.waiting_for_human and game.log == []    # nothing happens until input
    human.submit(A.Attack(game.to_act, (game.state.hands[game.to_act][0],)))
    match.run()
    assert len(game.log) >= 1


# --- S-09.3 offers, stalls ---------------------------------------------------------------

def test_agents_answer_100_offers_with_add_or_pass():
    offers = [s for s in state_corpus(1000) if s.phase == OFFER][:100]
    assert len(offers) == 100
    for state in offers:
        for agent in (HeuristicAgent(1), RandomAgent(1)):
            action = agent.act(view_for(state, state.to_act), legal_for(state))
            assert isinstance(action, (A.Attack, A.Pass)) and is_legal(state, action)
            assert not isinstance(action, A.Attack) or action.cards


def test_six_player_games_never_stall_or_add_illegally():
    for seed in range(10):
        play_match(6, seed, [HeuristicAgent(seed + s) if s % 2 else RandomAgent(seed + s) for s in range(6)])


def test_stall_detector_aborts_a_looping_agent_with_a_named_error():
    class AlwaysReveal:                                  # ignores the bot reveal limit on purpose
        def act(self, view, legal):
            reveals = [o for o in legal if isinstance(o, A.Reveal)]
            if reveals:
                return reveals[0]
            return A.Pass(view.seat) if A.Pass(view.seat) in legal else RandomAgent(0).act(view, legal)
    game = Game(5, 0)
    game.state = make(5, [["7S", "7H", "2C"], ["7H#2", "3S"], [], [], []], trump="H", attacker=0)
    match = Match(game, [AIController(AlwaysReveal()) for _ in range(5)], max_actions=200)
    game.play(A.Attack(0, (parse_card("7S"),)))
    with pytest.raises(StallError, match="no result after 200 actions"):
        match.run()


def test_bots_reveal_a_card_at_most_twice_per_turn():
    game = Game(5, 0)
    game.state = make(5, [["7S", "7H", "2C"], ["7H#2", "3S"], [], [], []], trump="H", attacker=0)
    game.play(A.Attack(0, (parse_card("7S"),)))          # scripted opening: the 7 is in play
    match = Match(game, [AIController(HeuristicAgent(s)) for s in range(5)])
    match.run()
    assert game.over
    reveals = [a for a in game.log if isinstance(a, A.Reveal)]
    assert 0 < len(reveals) <= 4                          # two cards, at most twice each


# --- T-10.1.1 / T-10.1.2 random agent and harness ----------------------------------------

def test_harness_reports_a_durak_rate_for_every_seat():
    rates = random_seat_rates(4, games=20)
    assert len(rates) == 4 and abs(sum(rates) - 1) < 1e-9


def test_harness_rotates_the_test_agent_and_counts_transfers():
    rate, transfers, reveals = test_agent_rate(4, 20, lambda s: HeuristicAgent(s))
    assert 0 <= rate <= 1 and transfers >= 0 and reveals >= 0


# --- T-10.2.1, T-10.3.1 choices are legal in sampled states -----------------------------------

def test_heuristic_choices_are_legal_in_every_sampled_state():
    for state in state_corpus(1000):
        action = HeuristicAgent(3).act(view_for(state, state.to_act), legal_for(state))
        assert is_legal(state, action), (state.phase, action)


# --- T-10.2.2 defend or take --------------------------------------------------------------

def test_takes_when_it_cannot_beat_and_defends_when_it_can_100_each():
    takes = defends = 0
    name = lambda rank, suit: str(Card(rank, suit))
    for i in range(100):
        rank = 3 + i % 11                               # attack ranks 3..13
        # Cannot beat: only a lower card of the same suit and a plain club, no trumps.
        state = make(3, [["2D"], [name(rank - 1, "S"), "2C"], ["4D"]], trump="H",
                     table=[{"attack": name(rank, "S"), "by": 0}], phase="defend", deck=0)
        takes += isinstance(HeuristicAgent(i, transfer=False).act(view_for(state, 1), legal_for(state)), A.Take)
        # Can beat cheaply: a higher card of the same suit.
        state = make(3, [["2D"], [name(rank + 1, "S"), "2C"], ["4D"]], trump="H",
                     table=[{"attack": name(rank, "S"), "by": 0}], phase="defend", deck=0)
        defends += isinstance(HeuristicAgent(i, transfer=False).act(view_for(state, 1), legal_for(state)), A.Defend)
    assert takes == 100 and defends == 100


# --- T-10.3.2 pile-on honours eligibility ------------------------------------------------------

def test_heuristic_pile_ons_in_six_player_games_are_always_eligible():
    for seed in range(10):
        game = play_match(6, seed, [HeuristicAgent(seed * 6 + s) for s in range(6)])
        assert game.over                                 # an ineligible add would raise


def test_opening_leads_the_lowest_plain_rank():
    state = make(3, [["KS", "4D", "4C", "2H"], ["5S", "6D", "7D"], ["6S"]], trump="H", deck=20)
    action = HeuristicAgent(0).act(view_for(state, 0), legal_for(state))
    assert action == A.Attack(0, (parse_card("4D"), parse_card("4C"))) or \
           action == A.Attack(0, (parse_card("4C"), parse_card("4D")))


# --- T-10.4.1 / T-10.4.2 transfer and reveal decisions -------------------------------------------

def test_transfers_with_a_plain_card_of_the_rank():
    state = make(3, [["2D"], ["7C", "AS"], ["4D", "5D"]], trump="H", table=[{"attack": "7S", "by": 0}], phase="defend")
    assert HeuristicAgent(0).act(view_for(state, 1), legal_for(state)) == A.Transfer(1, (parse_card("7C"),))


def test_reveals_a_trump_of_the_rank_for_free():
    state = make(3, [["2D"], ["7H", "AS"], ["4D", "5D"]], trump="H", table=[{"attack": "7S", "by": 0}], phase="defend")
    assert HeuristicAgent(0).act(view_for(state, 1), legal_for(state)) == A.Reveal(1, parse_card("7H"))


def test_a_third_reveal_of_the_same_card_in_a_turn_is_not_chosen():
    state = make(3, [["2D"], ["7H", "AS"], ["4D", "5D"]], trump="H", table=[{"attack": "7S", "by": 0}],
                 phase="defend", revealed=[[1, "7H"], [1, "7H"]])
    assert not isinstance(HeuristicAgent(0).act(view_for(state, 1), legal_for(state)), A.Reveal)


def test_phase_constants_are_the_engine_ones():
    assert (OPEN, OFFER, DEFEND) == ("open", "offer", "defend")
