"""F-15 game flow screens: S-15.1 game over (pause in real time is in test_ui_realtime.py)."""

import pygame
import pytest

from durak_engine import actions as A
from durak_engine.cards import parse_card
from durak_ui.seats import AI, HUMAN
from tests.turn_helpers import make
from tests.ui_driver import UIDriver


@pytest.fixture
def driver():
    d = UIDriver((1280, 720))
    yield d
    d.quit()


def test_game_over_names_the_durak_in_10_endings(driver):
    for seed in range(9):
        screen = driver.start_game([HUMAN, AI, AI, AI], seed=seed, ai_delay=0.0)
        screen.controllers[0] = screen.controllers[1].__class__(screen.controllers[1].agent)  # AI plays seat 0
        screen.match.controllers = screen.controllers
        screen.humans = []
        driver.frame()
        assert screen.game.over
        name = screen.labels[screen.game.durak]
        expected = "You are the durak!" if name == "You" else f"{name} is the durak!"
        assert expected in driver.log.texts()
    # The 10th: the last two players empty their hands together -> the defender is durak.
    screen = driver.start_game([HUMAN, AI], seed=1, ai_delay=2.0)
    screen.game.state = make(2, [["7S"], ["8S"]], trump="H")
    screen.game.play(A.Attack(0, (parse_card("7S"),)))
    screen.game.play(A.Defend(1, parse_card("8S"), 0))
    driver.frame()
    assert screen.game.durak == 1 and "AI 1 is the durak!" in driver.log.texts()


def test_continue_leaves_the_game_over_screen(driver):
    finished = []
    screen = driver.start_game([HUMAN, AI], seed=1, ai_delay=2.0, on_finish=finished.append)
    screen.game.state = make(2, [["7S"], ["8S", "2D"]], trump="H")
    screen.game.play(A.Attack(0, (parse_card("7S"),)))
    screen.game.play(A.Defend(1, parse_card("8S"), 0))
    driver.frame()
    driver.click_rect(driver.button("continue"))
    assert finished == [1]


def test_escape_opens_the_pause_overlay_and_resume_closes_it(driver):
    screen = driver.start_game([HUMAN, AI, AI], seed=1, ai_delay=0.5)
    driver.press(pygame.K_ESCAPE)
    assert screen.paused and "Paused" in driver.log.texts()
    driver.click_rect(driver.button("resume"))
    assert not screen.paused
