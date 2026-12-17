"""F-13 human input through injected clicks: S-13.1, S-13.2, S-13.3 and the E-04 goal
"a human can play a complete game against AI opponents with the mouse"."""

import pytest

from durak_engine import actions as A
from durak_engine.cards import parse_card
from durak_engine.state import OFFER, state_hash
from durak_ai.agents import HeuristicAgent, RandomAgent
from durak_ui.seats import AI, HUMAN
from tests.turn_helpers import make
from tests.ui_driver import UIDriver, free_table_point, perform, play_by_clicks


@pytest.fixture
def driver():
    d = UIDriver((1280, 720))
    yield d
    d.quit()


def human_opens(driver, players=4, ai_delay=2.0):
    """A game where seat 0 (human) has to open; AI seats wait (long delay)."""
    for seed in range(100):
        screen = driver.start_game([HUMAN] + [AI] * (players - 1), seed=seed, ai_delay=ai_delay)
        if screen.game.to_act == 0:
            return screen
    raise AssertionError("no seed where the human opens")


def test_a_human_can_play_complete_games_with_the_mouse(driver):
    for players, seed in ((2, 1), (4, 2), (8, 3)):
        screen = driver.start_game([HUMAN] + [AI] * (players - 1), seed=seed, ai_delay=0.0)
        agent = HeuristicAgent(seed)
        play_by_clicks(driver, agent.act)
        assert screen.game.over
        assert any(a.seat == 0 for a in screen.game.log)


# --- S-13.1 / T-13.1.1 hit-testing ----------------------------------------------------------

def test_twenty_rapid_clicks_play_the_card_exactly_once(driver):
    screen = human_opens(driver)
    card = screen.sorted_hand()[0]
    driver.click_corner(driver.hand_rect(card))
    point = free_table_point(driver)
    for _ in range(20):
        driver.click(point)
    human_actions = [a for a in screen.game.log if a.seat == 0]
    assert human_actions == [A.Attack(0, (card,))]


def test_only_playable_cards_are_highlighted(driver):
    screen = human_opens(driver)
    hand = driver.log.of("hand")
    assert all(e.mark == "legal" for e in hand)                 # any card may open
    perform(driver, A.Attack(0, (screen.sorted_hand()[0],)))
    rank = screen.game.state.table[0].attack.rank
    for entry in driver.log.of("hand"):                          # now offered to add: same rank only
        assert (entry.mark == "legal") == (parse_card(entry.card).rank == rank)


# --- S-13.1 / T-13.1.2 buttons appear only when legal --------------------------------------------

def test_buttons_match_the_legal_actions_in_every_frame(driver):
    screen = driver.start_game([HUMAN, AI, AI], seed=4, ai_delay=0.0)
    agent = RandomAgent(4)
    checked = 0

    def check(d):
        nonlocal checked
        legal = screen.legal()
        expected = set()
        expected |= {"take"} if any(isinstance(o, A.Take) for o in legal) else set()
        expected |= {"reveal"} if any(isinstance(o, A.Reveal) for o in legal) else set()
        expected |= {"pass"} if any(isinstance(o, A.Pass) for o in legal) else set()
        if not screen.game.over and not screen.paused:
            assert {e.mark for e in d.log.of("button")} == expected
            checked += 1
    play_by_clicks(driver, agent.act, on_frame=check)
    assert checked > 20


# --- S-13.1 / T-13.1.3 illegal clicks: a reason and no change ----------------------------------------

def test_ten_illegal_clicks_each_show_a_reason_and_change_nothing(driver):
    screen = driver.start_game([AI, HUMAN, AI], seed=1, ai_delay=2.0)
    screen.game.state = make(3, [["2C", "9C"], ["8S", "9S", "3H", "7C", "KD", "QD", "7D"], ["4C"]], trump="H",
                             table=[{"attack": "7S", "by": 0}, {"attack": "9D", "by": 0, "defence": "10D"}],
                             phase="defend", attacker=0)
    screen.viewer = 1
    driver.frame()
    state = screen.game.state

    def attempt(steps):
        before, log_len = state_hash(screen.game.state), len(screen.game.log)
        screen.selected, screen.message = [], ""
        steps()
        assert screen.message, "no reason shown"
        assert state_hash(screen.game.state) == before and len(screen.game.log) == log_len
        return screen.message

    reasons = [
        attempt(lambda: (driver.click_corner(driver.hand_rect(parse_card("3H"))),        # trump beats 7S...
                         driver.click_corner(driver.attack_rect(1)))),                   # ...but 9D is beaten
        attempt(lambda: (driver.click_corner(driver.hand_rect(parse_card("8S"))),
                         driver.click(free_table_point(driver)))),                       # 8 is not the rank
        attempt(lambda: driver.click(free_table_point(driver))),                         # nothing selected
        attempt(lambda: driver.click_corner(driver.hand_rect(parse_card("2C"))) if False else
                driver.click_corner(driver.hand_rect(parse_card("KD")))),                 # KD can't play
        attempt(lambda: (driver.click_corner(driver.hand_rect(parse_card("8S"))),
                         driver.click_corner(driver.hand_rect(parse_card("9S"))),
                         driver.click_corner(driver.attack_rect(0)))),                   # two cards, one attack
        attempt(lambda: (driver.click_corner(driver.hand_rect(parse_card("7C"))),
                         driver.click_corner(driver.attack_rect(1)))),                   # already beaten
        attempt(lambda: (driver.click_corner(driver.hand_rect(parse_card("7C"))),
                         driver.click(free_table_point(driver)))),                       # transfer after a defence
        attempt(lambda: driver.click_corner(driver.hand_rect(parse_card("QD")))),         # QD can't play
        attempt(lambda: (driver.click_corner(driver.hand_rect(parse_card("7D"))),
                         driver.click(free_table_point(driver)))),                       # transfer after a defence
        attempt(lambda: (driver.click_corner(driver.hand_rect(parse_card("9S"))),
                         driver.click_corner(driver.attack_rect(1)))),                   # already beaten
    ]
    assert len(reasons) == 10
    assert any("DOES_NOT_BEAT" in r or "ALREADY_DEFENDED" in r for r in reasons)
    assert any("DEFENCE_STARTED" in r for r in reasons)


# --- S-13.2 / T-13.2.1, T-13.2.2 choosing targets, returned cards ------------------------------------

def test_human_defends_any_6_of_8_and_the_turn_ends_without_more_input(driver):
    from tests.test_ui_render import eight_attack_screen
    trumps = ["8H", "9H", "10H", "JH", "QH", "KH", "AH", "8H#2"]
    screen = eight_attack_screen(driver, list(trumps))
    turn = screen.game.state.turn
    for i, target in enumerate((7, 5, 3, 1, 0, 6)):              # an unusual choice of 6
        perform(driver, A.Defend(1, parse_card(trumps[i]), target))
        driver.frame()
    assert screen.game.state.turn == turn + 1 and screen.game.state.last_result["success"]
    assert sorted(screen.game.state.last_result["returned"]) == [[0, "7C"], [0, "7H"]]   # indices 2, 4


def test_returned_cards_are_shown_in_the_owners_hand(driver):
    screen = driver.start_game([HUMAN, AI, AI], seed=1, ai_delay=2.0)
    screen.game.state = make(3, [["7S", "7D", "2D"], ["7C", "3S"], ["8C"]], trump="H")
    driver.frame()
    perform(driver, A.Attack(0, (parse_card("7S"), parse_card("7D"))))   # A attacks (human)
    game = screen.game
    while game.state.phase == OFFER:                                     # scripted moves from here
        game.play(A.Pass(game.state.to_act))
    game.play(A.Transfer(1, (parse_card("7C"),)))
    while game.state.phase == OFFER:
        game.play(A.Pass(game.state.to_act))
    game.play(A.Defend(2, parse_card("8C"), 2))                          # C beats only 7C
    driver.frame()
    marked = {e.card for e in driver.log.of("hand") if e.mark == "returned"}
    assert marked == {"7S", "7D"}


# --- S-13.3 / T-13.3.1, T-13.3.2 pile-on prompts --------------------------------------------------

def test_human_is_prompted_once_per_offer_over_20_offers(driver):
    """Every offer is answered by exactly one human action (add or pass), so the
    prompt count must always be answered offers + the one on screen now."""
    answered, seed = 0, 6
    screen = driver.start_game([HUMAN, AI, AI, AI], seed=seed, ai_delay=0.0)
    while answered < 20:
        if screen.game.over:
            seed += 1
            screen = driver.start_game([HUMAN, AI, AI, AI], seed=seed, ai_delay=0.0)
            answered_before_game = answered
            continue
        if screen.human_to_act and screen.game.state.phase == OFFER:
            assert screen.prompt_count == answered - answered_in_earlier_games(screen, answered) + 1
            assert "Add cards of a rank on the table, or Pass" in driver.log.texts()
            perform(driver, A.Pass(0))                     # Pass closes the offer with 0 cards
            answered += 1
        elif screen.human_to_act:
            perform(driver, HeuristicAgent(1).act(screen.game.view(0), screen.game.legal()))
        else:
            driver.frame()


def answered_in_earlier_games(screen, answered) -> int:
    """Offers answered in previous games (this screen's own count starts at 0)."""
    in_this_game = sum(1 for a in screen.game.log if a.seat == 0 and isinstance(a, A.Pass))
    return answered - in_this_game


def test_add_plays_the_selected_cards_during_an_offer(driver):
    screen = driver.start_game([AI, AI, HUMAN], seed=1, ai_delay=2.0)
    screen.game.state = make(3, [["2D"], ["3S", "4S"], ["7C", "7D", "9C"]], trump="H",
                             table=[{"attack": "7S", "by": 0}], phase="offer", to_act=2)
    screen.viewer = 2
    driver.frame()
    assert screen.prompt_count == 1
    perform(driver, A.Attack(2, (parse_card("7C"), parse_card("7D"))))
    assert screen.game.log[-1] == A.Attack(2, (parse_card("7C"), parse_card("7D")))


def test_a_human_out_of_reach_at_six_players_is_never_prompted(driver):
    # Seat 4 is 3 seats from defender 1: never eligible, so never offered.
    screen = driver.start_game([AI, AI, AI, AI, HUMAN, AI], seed=1, ai_delay=2.0)
    screen.game.state = make(6, [["7S", "2C"], ["3S", "4S", "5S"], ["7D", "9D"], ["2D"], ["7C", "8C"], ["2H"]],
                             trump="H", attacker=0)
    screen.viewer = 4
    screen.prompt_count, screen._prompt_key = 0, None
    game = screen.game
    game.play(A.Attack(0, (parse_card("7S"),)))
    turn = game.state.turn
    while game.state.turn == turn:                        # step the AI through this one turn
        assert game.to_act != 4
        screen._ai_step(driver.app.now())
        driver.frame()
    assert screen.prompt_count == 0
    assert all(a.seat != 4 for a in game.log)
