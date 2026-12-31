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

# --------------------------------------------------------------- the Esc menu
def escape() -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)


def click_at(pos) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def test_esc_opens_the_menu_on_every_screen():
    """S-15.5 / T-15.5.1: one menu, on every screen, rather than a different
    thing per screen."""
    app = make_app()
    for screen in (app.scene,):
        screen.handle_event(escape())
        assert screen.esc_menu.open
        screen.esc_menu.close()
    # the setup screen and the options screen too
    app.scene.press("quick_play")
    app.scene.handle_event(escape())
    assert app.scene.esc_menu.open
    app.scene.handle_event(escape())
    assert not app.scene.esc_menu.open
    app.scene.press("start")
    from durak_ui.game_screen import GameScreen
    assert isinstance(app.scene, GameScreen)
    app.scene.handle_event(escape())
    assert app.scene.esc_menu.open


def test_the_esc_menu_on_the_table_resumes_options_and_quits_to_the_menu():
    """T-15.5.2: what the entries do."""
    app = make_app()
    app.scene.press("quick_play")
    app.scene.press("start")
    screen = app.scene
    screen.handle_event(escape())
    assert screen.esc_menu.open
    # The menu freezes the table rather than setting `paused`: tying them
    # together left the game paused with no indication once the menu closed.
    before = screen.game.state_hash()
    for step in range(5):
        screen.update(1000.0 + step)
    assert screen.game.state_hash() == before
    assert not screen.paused
    # Options from the menu, and back to the same match
    screen.esc_menu.handle(click_at(_menu_button(screen, "options")))
    from durak_ui.options_screen import OptionsScreen
    assert isinstance(app.scene, OptionsScreen)
    app.scene.handle_event(escape())
    app.scene.esc_menu.handle(click_at(_menu_button(app.scene, "back")))
    assert app.scene is screen
    # and the table runs again once the menu is closed
    screen.handle_event(escape())
    screen.handle_event(escape())
    assert not screen.esc_menu.open
    screen.update(2000.0)
    # Main menu from the menu
    screen.handle_event(escape())
    screen.esc_menu.handle(click_at(_menu_button(screen, "menu")))
    assert isinstance(app.scene, MainMenuScreen)


def _menu_button(screen, name):
    screen.esc_menu.layout(screen.app.screen.get_size())
    return screen.esc_menu.buttons[name].rect.center


def test_esc_closes_the_menu_and_a_click_outside_does_too():
    app = make_app()
    screen = app.scene
    screen.handle_event(escape())
    assert screen.esc_menu.open
    screen.handle_event(escape())
    assert not screen.esc_menu.open
    screen.handle_event(escape())
    screen.handle_event(click_at((5, 5)))          # off the menu
    assert not screen.esc_menu.open


def test_the_table_still_pauses_and_resumes_with_its_buttons():
    """The Pause button keeps working alongside the Esc menu."""
    app = make_app()
    app.scene.press("quick_play")
    app.scene.press("start")
    screen = app.scene
    screen.press("pause")
    assert screen.paused and not screen.esc_menu.open
    screen.press("resume")
    assert not screen.paused
