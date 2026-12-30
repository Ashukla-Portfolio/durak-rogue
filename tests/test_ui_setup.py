"""Quick-play seat setup (T-14.1.2): seat buttons, presets, the validation
message and Back. The Start flow into GameScreen is covered by
tests/test_ui_flow.py once the game screen exists - pressing Start here with
an invalid setup must not even import it."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from durak_ui.seats import AI, HUMAN
from durak_ui.setup_screen import SetupScreen

pygame.font.init()
pygame.display.init()


class FakeApp:
    """The setup screen only needs app.screen.get_size() and app.switch()."""

    def __init__(self, size=(1280, 720)):
        self.screen = pygame.Surface(size)
        self.switched = None
        self.running = True

    def switch(self, scene) -> None:
        self.switched = scene


def make_screen(**kwargs):
    app = FakeApp()
    return SetupScreen(app, **kwargs), app


def test_default_config_and_count_buttons():
    screen, _app = make_screen()
    assert screen.seats.seats == 4
    screen.press("more")
    assert screen.seats.seats == 5
    screen.press("fewer")
    assert screen.seats.seats == 4


def test_presets_and_seat_toggles():
    screen, _app = make_screen()
    screen.press("preset_humans")
    assert screen.seats.kinds == [HUMAN] * 4
    screen.press("seat0")
    assert screen.seats.kinds[0] == AI
    screen.press("preset_ai")
    assert screen.seats.kinds == [HUMAN, AI, AI, AI]


def test_start_blocked_without_a_human():
    screen, app = make_screen()
    screen.press("preset_humans")
    for seat in range(4):
        screen.press(f"seat{seat}")
    assert screen.seats.problem() is not None
    screen.press("start")
    assert screen.message                 # shows why it cannot start
    assert app.switched is None           # and starts nothing


def test_back_calls_on_back():
    went = []
    screen, _app = make_screen(on_back=lambda: went.append(True))
    assert "back" in screen.buttons
    screen.press("back")
    assert went == [True]


def test_click_event_hits_a_seat_button():
    screen, _app = make_screen()
    rect = screen.buttons["seat0"].rect
    event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(rect.centerx, rect.centery), button=1)
    screen.handle_event(event)
    assert screen.seats.kinds[0] == AI


def test_draw_runs_headless_and_labels_seats():
    screen, app = make_screen()
    screen.draw(app.screen)
    assert screen.buttons["seat0"].label.startswith("Seat 1: Human")
    screen.press("preset_humans")
    screen.draw(app.screen)
    assert screen.buttons["seat0"].label == "Seat 1: Human (Player 1)"