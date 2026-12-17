"""S-15.3 main menu (T-15.3.1) and S-14.3 hot-seat limited to quick play (T-14.3.1)."""

import pygame
import pytest

from durak_ui.game_screen import GameScreen
from durak_ui.menu import MainMenuScreen
from durak_ui.run_screens import EncounterClearedScreen
from durak_ui.setup_screen import SetupScreen
from tests.ui_driver import UIDriver


@pytest.fixture
def driver():
    d = UIDriver((1280, 720))               # starts at the main menu
    yield d
    d.quit()


def to_menu(driver) -> MainMenuScreen:
    driver.app.switch(MainMenuScreen(driver.app))
    driver.frame()
    return driver.scene


def test_the_app_opens_on_the_main_menu(driver):
    driver.frame()
    assert isinstance(driver.scene, MainMenuScreen)
    assert [e.text for e in driver.log.of("button")] == ["Start run", "Quick play", "Quit"]


def test_each_menu_entry_leads_to_its_destination_3_of_3(driver):
    for _ in range(3):
        menu = to_menu(driver)
        driver.click_rect(menu.buttons["start_run"].rect)
        assert isinstance(driver.scene, GameScreen)
        assert driver.scene.game.players == 2                      # encounter 1: one opponent
        assert "Encounter 1  |  Score 0" in driver.log.texts()

        menu = to_menu(driver)
        driver.click_rect(menu.buttons["quick_play"].rect)
        assert isinstance(driver.scene, SetupScreen)

        menu = to_menu(driver)
        driver.click_rect(menu.buttons["quit"].rect)
        assert driver.app.running is False                          # the loop ends; run() returns 0
        driver.app.running = True


def test_runs_always_have_exactly_one_human_and_never_reach_hot_seat_setup(driver):
    for start in range(20):
        menu = to_menu(driver)
        driver.app.visited.clear()
        driver.click_rect(menu.buttons["start_run"].rect)
        for encounter in range(3):                                  # a few encounters deep
            screen = driver.scene
            assert isinstance(screen, GameScreen)
            assert screen.seats.humans == [0] and screen.seats.seats >= 2
            screen.on_finish(1)                                     # scripted: an AI is durak
            driver.frame()
            assert isinstance(driver.scene, EncounterClearedScreen)
            driver.click_rect(driver.scene.buttons["continue"].rect)
        assert "SetupScreen" not in driver.app.visited
    # Hot-seat (several humans) is reachable through Quick play only:
    menu = to_menu(driver)
    driver.click_rect(menu.buttons["quick_play"].rect)
    setup = driver.scene
    driver.click_rect(setup.buttons["preset_humans"].rect)
    driver.click_rect(setup.buttons["start"].rect)
    assert len(driver.scene.seats.humans) > 1


def test_quitting_a_run_from_pause_scores_nothing_and_returns_to_the_menu(driver):
    menu = to_menu(driver)
    driver.click_rect(menu.buttons["start_run"].rect)
    screen = driver.scene
    driver.press(pygame.K_ESCAPE)
    driver.click_rect(driver.button("quit"))
    assert isinstance(driver.scene, MainMenuScreen)
    assert "EncounterClearedScreen" not in driver.app.visited


def test_back_from_quick_play_returns_to_the_menu(driver):
    menu = to_menu(driver)
    driver.click_rect(menu.buttons["quick_play"].rect)
    driver.click_rect(driver.scene.buttons["back"].rect)
    assert isinstance(driver.scene, MainMenuScreen)
