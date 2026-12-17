"""F-14 local hot-seat: S-14.1 (seat setup) and S-14.2 (hand privacy), plus the E-04 goal
"a complete hot-seat game without any other human's hand ever being shown"."""

import pytest

from durak_ai.agents import HeuristicAgent
from durak_ui.game_screen import GameScreen
from durak_ui.seats import AI, HUMAN, SeatConfig
from durak_ui.setup_screen import SetupScreen
from tests.ui_driver import UIDriver, play_by_clicks


@pytest.fixture
def driver():
    d = UIDriver((1280, 720))
    yield d
    d.quit()


# --- S-14.1 / T-14.1.1 seat configuration model ------------------------------------------------

def test_invalid_setups_are_rejected_and_presets_accepted():
    assert SeatConfig([AI, AI, AI]).problem() == "At least one seat must be human."
    assert SeatConfig([HUMAN]).problem() == "Choose 2 to 8 seats."
    assert SeatConfig([HUMAN] * 9).problem() == "Choose 2 to 8 seats."
    for n in range(2, 9):
        assert SeatConfig.one_human(n).problem() is None
        assert SeatConfig.all_human(n).problem() is None


def test_labels():
    assert SeatConfig.one_human(3).labels() == ["You", "AI 1", "AI 2"]
    assert SeatConfig([HUMAN, AI, HUMAN]).labels() == ["Player 1", "AI 1", "Player 2"]


# --- S-14.1 / T-14.1.2 seat setup screen ---------------------------------------------------

def test_setup_screen_starts_games_at_2_and_8_seats_with_the_right_deck(driver):
    for target, deck_size in ((2, 24), (8, 104)):
        setup = SetupScreen(driver.app)
        driver.app.switch(setup)
        driver.frame()
        while setup.seats.seats != target:
            driver.click_rect(setup.buttons["fewer" if setup.seats.seats > target else "more"].rect)
        driver.click_rect(setup.buttons["preset_humans"].rect)
        driver.click_rect(setup.buttons["start"].rect)
        game = driver.scene.game
        assert isinstance(driver.scene, GameScreen) and game.players == target
        state = game.state
        total = len(state.deck) + sum(len(h) for h in state.hands)
        assert total == deck_size


def test_setup_screen_refuses_a_setup_with_no_human(driver):
    setup = SetupScreen(driver.app)
    driver.app.switch(setup)
    driver.frame()
    driver.click_rect(setup.buttons["seat0"].rect)                # the only human -> AI
    driver.click_rect(setup.buttons["start"].rect)
    assert driver.scene is setup and setup.message == "At least one seat must be human."


# --- S-14.2 / T-14.2.1, T-14.2.2 handoffs and privacy -------------------------------------------

def privacy_check(screen, stats):
    """Called after every frame: no face-up card of a non-active human's hand may be drawn."""
    def check(d):
        stats["frames"] += 1
        state = screen.game.state
        revealed = {str(c) for _, c in state.revealed}
        public = revealed | {str(p.attack) for p in state.table} | {str(p.defence) for p in state.table if p.defence}
        if state.deck:
            public.add(str(state.deck[0]))
        if screen.handoff_to is not None:
            stats["handoff_frames"] += 1
            assert d.log.of("handoff") and not d.log.of("hand")      # the pass screen hides everything
            assert not d.log.faces() or all(e.card in public for e in d.log.faces())
            return
        for human in screen.humans:
            if human == screen.viewer:
                continue
            private = {str(c) for c in state.hands[human]} - public
            leaked = [e.card for e in d.log.faces() if e.card in private]
            assert not leaked, f"frame {stats['frames']}: {screen.labels[human]}'s {leaked} shown"
        assert all(e.seat == screen.viewer for e in d.log.of("hand"))
    return check


@pytest.mark.parametrize("kinds,seed", [([HUMAN, HUMAN, AI, HUMAN], 2), ([HUMAN, HUMAN], 5),
                                        ([HUMAN, AI, HUMAN, AI, HUMAN, AI, HUMAN, AI], 9)])
def test_complete_hot_seat_games_never_show_another_humans_hand(driver, kinds, seed):
    screen = driver.start_game(kinds, seed=seed, ai_delay=0.0)
    stats = {"frames": 0, "handoff_frames": 0}
    agent = HeuristicAgent(seed)
    check = privacy_check(screen, stats)
    check(driver)                                                    # the first frame, drawn at start
    play_by_clicks(driver, agent.act, on_frame=check)
    assert screen.game.over
    assert screen.handoff_count >= 20                               # at least 20 handoffs checked
    assert stats["handoff_frames"] >= screen.handoff_count           # the pass screen showed each time


def test_pass_screen_appears_whenever_control_moves_between_humans(driver):
    screen = driver.start_game([HUMAN, HUMAN, HUMAN], seed=3, ai_delay=0.0)
    assert screen.handoff_to == 0 and driver.log.of("handoff")       # even the first player
    shown, last_viewer = 0, None
    agent = HeuristicAgent(3)
    while shown < 20 and not screen.game.over:
        if screen.handoff_to is not None:
            assert "Pass the device to " + screen.labels[screen.handoff_to] in driver.log.texts()
            shown += 1
            driver.click((5, 5))
            assert screen.viewer != last_viewer or last_viewer is None
            last_viewer = screen.viewer
        elif screen.human_to_act:
            from tests.ui_driver import perform
            perform(driver, agent.act(screen.game.view(screen.viewer), screen.game.legal()))
        else:
            driver.frame()
    assert shown == 20
