"""Real-time UI checks (project decision: run in real time, in the normal suite).

S-12.5 / T-12.5.1 AI pacing: 20 gaps at 1.0 s (about 21 s).
S-15.2 / T-15.2.1 pause: 30 s paused with no engine action (about 31 s).
"""

import time

import pygame
import pytest

from durak_ui import config
from durak_ui.seats import AI, HUMAN
from tests.ui_driver import UIDriver


@pytest.fixture
def driver():
    d = UIDriver((1280, 720))
    yield d
    d.quit()


def test_ai_delay_is_limited_to_0_to_2_seconds():
    assert config.clamp_ai_delay(-1) == 0.0 and config.clamp_ai_delay(5) == 2.0
    assert config.clamp_ai_delay(1.0) == 1.0


def test_at_zero_delay_an_ai_turn_resolves_within_one_frame(driver):
    for seed in range(50):
        screen = driver.start_game([HUMAN, AI, AI, AI], seed=seed, ai_delay=0.0)
        # start_game ran exactly one frame: the AI must already have handed over to the human.
        assert screen.game.over or screen.game.to_act == 0
        if screen.game.log:
            return                                       # found a game where the AI moved first
    raise AssertionError("no seed where the AI moves first")


def test_ai_actions_are_one_second_apart_over_20_actions(driver):
    screen = driver.start_game([AI, AI, AI, AI], seed=3, ai_delay=1.0)
    deadline = time.monotonic() + 30
    while len(screen.ai_action_times) < 21 and time.monotonic() < deadline:
        driver.run_for(0.25)
    times = screen.ai_action_times[:21]
    gaps = [b - a for a, b in zip(times, times[1:])]
    assert len(gaps) == 20
    assert all(0.9 <= g <= 1.1 for g in gaps), gaps


def test_thirty_seconds_of_pause_change_nothing_and_resume_continues(driver):
    screen = driver.start_game([AI, AI, AI, AI], seed=4, ai_delay=0.1)
    driver.run_for(0.5)                                  # let a few AI actions happen
    driver.press(pygame.K_ESCAPE)
    assert screen.paused
    actions, state = len(screen.game.log), screen.game.hash()
    driver.run_for(30)
    assert len(screen.game.log) == actions               # nothing happened while paused
    driver.press(pygame.K_ESCAPE)
    assert not screen.paused and screen.game.hash() == state
    driver.run_for(0.5)
    assert len(screen.game.log) > actions                # play carries on from the same state
