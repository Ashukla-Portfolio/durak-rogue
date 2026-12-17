"""E-05 in the UI: S-16.3 run summary screen and the encounter-to-encounter flow."""

import pytest

from durak_run.run import ENDED
from durak_ui.game_screen import GameScreen
from durak_ui.run_screens import EncounterClearedScreen, RunFlow, RunSummaryScreen
from tests.ui_driver import UIDriver


@pytest.fixture
def driver():
    d = UIDriver((1280, 720))
    yield d
    d.quit()


def finish_current(flow, player_is_durak: bool) -> None:
    """Script the end of the current encounter (as the game screen would report it)."""
    durak = 0 if player_is_durak else 1
    flow.game_screen.on_finish(durak)


def test_summary_shows_seed_score_and_final_opponents_in_10_scripted_runs(driver):
    exits = []
    for run_no in range(10):
        flow = RunFlow(driver.app, seed=100 + run_no, on_exit=lambda: exits.append(1))
        durak_in = run_no + 1                                   # durak in encounter 1..10
        for number in range(1, durak_in + 1):
            driver.frame()
            assert isinstance(driver.scene, GameScreen)
            finish_current(flow, player_is_durak=(number == durak_in))
            if number < durak_in:
                driver.frame()
                assert isinstance(driver.scene, EncounterClearedScreen)
                driver.click_rect(driver.scene.buttons["continue"].rect)
        driver.frame()
        screen = driver.scene
        assert isinstance(screen, RunSummaryScreen) and flow.run.state == ENDED
        last = flow.run.history[-1]
        texts = screen.log.texts()
        assert f"Seed: {flow.run.seed}" in texts
        assert f"Score: {durak_in - 1} encounters survived" in texts          # durak in 4 gives 3
        assert any(t.startswith(f"Final encounter: {last.opponents} opponent") for t in texts)
        driver.click_rect(screen.buttons["continue"].rect)
    assert len(exits) == 10


def test_each_encounter_uses_the_scheduled_number_of_opponents(driver):
    flow = RunFlow(driver.app, seed=5)
    for number in range(1, 8):
        driver.frame()
        game = driver.scene.game
        assert game.players == min(7, 1 + (number - 1) // 2) + 1
        assert f"Encounter {number}  |  Score {number - 1}" in driver.log.texts()
        finish_current(flow, player_is_durak=False)
        driver.frame()
        texts = driver.scene.log.texts()
        assert texts[0] == f"Encounter {number} survived!" and texts[1] == f"Score: {number}"
        driver.click_rect(driver.scene.buttons["continue"].rect)
