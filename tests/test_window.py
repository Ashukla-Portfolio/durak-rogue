"""S-01.1 / T-01.1.3: the window opens, resizes, and closes cleanly."""

import os
import subprocess
import sys
import time
from pathlib import Path

import pygame
import pytest

from durak_ui import config
from durak_ui.app import App

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def app():
    a = App()
    yield a
    pygame.quit()


def test_opens_at_configured_size_with_title(app):
    assert app.screen.get_size() == config.WINDOW_SIZE
    assert pygame.display.get_caption()[0] == "durak-rogue"


def test_resize_is_clamped_to_minimum(app):
    app.step([pygame.event.Event(pygame.VIDEORESIZE, w=400, h=300, size=(400, 300))])
    assert app.screen.get_size() == config.MIN_WINDOW_SIZE


def test_resize_larger_is_accepted(app):
    app.step([pygame.event.Event(pygame.VIDEORESIZE, w=1600, h=900, size=(1600, 900))])
    assert app.screen.get_size() == (1600, 900)


def test_close_event_stops_the_loop(app):
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    assert app.step(pygame.event.get()) is False


def run_game_process(seconds: float):
    """Launch `python -m durak_ui` headless and close it after `seconds`."""
    env = dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    return subprocess.run([sys.executable, "-m", "durak_ui", "--quit-after", str(seconds)],
                          cwd=REPO_ROOT, env=env, capture_output=True, text=True, timeout=seconds + 60)


def test_close_exits_with_code_zero():
    result = run_game_process(0.5)
    assert result.returncode == 0, result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.epic_end
def test_runs_60_seconds_without_exception():
    # T-01.1.3 in real time; run at the end of each epic with: pytest -m epic_end
    start = time.monotonic()
    result = run_game_process(60)
    assert time.monotonic() - start >= 60
    assert result.returncode == 0, result.stderr
    assert "Traceback" not in result.stderr
