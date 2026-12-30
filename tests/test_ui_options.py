"""Options screen (S-15.4, T-15.4.1): reached from both menus, the settings
apply at once, and a match in progress survives the trip. Headless on SDL's
dummy driver (tests/conftest.py)."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from durak_ui import config
from durak_ui.app import App
from durak_ui.game_screen import GameScreen
from durak_ui.menu import MainMenuScreen
from durak_ui.options_screen import DELAY_STEP, OptionsScreen, SIZES
from durak_ui.seats import SeatConfig


def make_app(ai_delay=0.6) -> App:
    return App(size=(1280, 720), ai_delay=ai_delay)


def test_options_is_on_the_main_menu():
    app = make_app()
    app.scene.press("options")
    assert isinstance(app.scene, OptionsScreen)
    app.scene.press("back")
    assert isinstance(app.scene, MainMenuScreen)


def test_ai_delay_steps_and_clamps():
    app = make_app(ai_delay=0.6)
    app.scene.press("options")
    screen = app.scene
    screen.press("delay_up")
    assert app.ai_delay == round(0.6 + DELAY_STEP, 2)
    screen.press("delay_down")
    assert app.ai_delay == 0.6
    for _ in range(40):
        screen.press("delay_up")
    assert app.ai_delay == config.AI_DELAY_RANGE[1]          # clamped at the top
    for _ in range(60):
        screen.press("delay_down")
    assert app.ai_delay == config.AI_DELAY_RANGE[0]          # and at the bottom


def test_window_size_steps_and_clamps():
    app = make_app()
    app.scene.press("options")
    screen = app.scene
    assert screen.size_index == SIZES.index((1280, 720))     # starts at the current size
    screen.press("size_up")
    assert app.screen.get_size() == SIZES[screen.size_index]
    screen.press("size_down")
    assert app.screen.get_size() == (1280, 720)
    for _ in range(10):
        screen.press("size_up")
    assert app.screen.get_size() == SIZES[-1]                # clamped at the top
    for _ in range(20):
        screen.press("size_down")
    assert app.screen.get_size() == SIZES[0]


def test_the_delay_reaches_a_match_in_progress():
    app = make_app(ai_delay=1.0)
    screen = GameScreen(app, SeatConfig.one_human(3), 1)
    assert screen.ai_delay == 1.0
    app.ai_delay = 0.25                                      # Options changes it
    assert screen.ai_delay == 0.25                          # and the match follows
    pinned = GameScreen(app, SeatConfig.one_human(3), 1, ai_delay=2.0)
    app.ai_delay = 0.0
    assert pinned.ai_delay == 2.0                           # an explicit pin wins


def test_pause_menu_opens_options_and_returns_to_the_same_match():
    app = make_app()
    screen = GameScreen(app, SeatConfig.one_human(3), 6)
    app.switch(screen)
    screen.press("pause")
    screen.press("options")
    assert isinstance(app.scene, OptionsScreen)
    before = screen.game.state_hash()
    app.scene.press("back")
    assert app.scene is screen                              # the same match, not a new one
    assert screen.paused and screen.game.state_hash() == before


def test_options_draw_logs_its_controls():
    app = make_app()
    app.scene.press("options")
    app.scene.draw(app.screen)
    texts = app.scene.log.texts()
    assert "Options" in texts
    assert any(t.startswith("AI delay:") for t in texts)
    assert any(t.startswith("Window:") for t in texts)
    assert {e.mark for e in app.scene.log.of("button")} == {
        "delay_down", "delay_up", "size_down", "size_up", "back"}