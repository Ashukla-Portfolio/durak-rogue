"""Main menu and app shell (T-15.3.1, S-15.3): routing, the deferred
Start-run notice, quit, resize clamping and the event-injection frame step.
Headless on SDL's dummy driver (tests/conftest.py)."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from durak_ui.app import App, clamp_size
from durak_ui.menu import MainMenuScreen
from durak_ui.setup_screen import SetupScreen


def make_app() -> App:
    return App(size=(1280, 720), ai_delay=0.0)


def test_starts_on_main_menu():
    app = make_app()
    assert isinstance(app.scene, MainMenuScreen)
    assert app.visited == ["MainMenuScreen"]


def test_quick_play_routing_and_back():
    app = make_app()
    app.scene.press("quick_play")
    assert isinstance(app.scene, SetupScreen)
    app.scene.press("back")
    assert isinstance(app.scene, MainMenuScreen)
    assert app.visited == ["MainMenuScreen", "SetupScreen", "MainMenuScreen"]


def test_start_run_is_deferred_not_fake():
    app = make_app()
    screen = app.scene
    screen.press("start_run")
    assert screen.message                 # says runs arrive with E-05
    assert app.scene is screen            # and starts nothing


def test_quit_closes_the_app():
    app = make_app()
    app.scene.press("quit")
    assert not app.running


def test_injected_quit_stops_the_step():
    app = make_app()
    assert app.step([pygame.event.Event(pygame.QUIT)]) is False
    assert not app.running


def test_resize_never_below_the_minimum():
    app = make_app()
    assert clamp_size(100, 100) == (800, 600)
    app.step([pygame.event.Event(pygame.VIDEORESIZE, w=100, h=100, size=(100, 100))])
    assert app.screen.get_size() == (800, 600)


def test_draw_logs_title_and_buttons():
    app = make_app()
    app.step([])
    assert "durak-rogue" in app.scene.log.texts()
    assert {e.mark for e in app.scene.log.of("button")} == {
        "start_run", "quick_play", "options", "quit"}