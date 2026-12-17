"""Event-injection UI driver (the project's automated stand-in for MANUAL checks).

Runs the real App with SDL's dummy video driver. Input is injected as real
pygame events (pygame.event.post), then one frame is processed. Tests read
the game state and the renderer's DrawLog of the last frame.
"""

import time

import pygame

from durak_ui.app import App
from durak_ui.game_screen import GameScreen
from durak_ui.seats import SeatConfig


class UIDriver:
    def __init__(self, size=(1280, 720), ai_delay: float = 0.0, start=None):
        self.app = App(size, ai_delay=ai_delay, start=start)

    # --- frames and input --------------------------------------------------------
    def frame(self, count: int = 1) -> None:
        for _ in range(count):
            self.app.step(pygame.event.get())

    def click(self, pos) -> None:
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=tuple(int(v) for v in pos), button=1))
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=tuple(int(v) for v in pos), button=1))
        self.frame()

    def click_rect(self, rect) -> None:
        x, y, w, h = rect
        self.click((x + w / 2, y + h / 2))

    def click_corner(self, rect) -> None:
        """Click a card's visible top-left corner (safe even when cards overlap)."""
        x, y, w, h = rect
        self.click((x + 4, y + 4))

    def press(self, key) -> None:
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=""))
        pygame.event.post(pygame.event.Event(pygame.KEYUP, key=key, mod=0, unicode=""))
        self.frame()

    def resize(self, w: int, h: int) -> None:
        pygame.event.post(pygame.event.Event(pygame.VIDEORESIZE, w=w, h=h, size=(w, h)))
        self.frame()

    def run_for(self, seconds: float, fps: int = 60) -> None:
        """Run frames in real time (for the real-time pacing and pause checks)."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.frame()
            time.sleep(1 / fps)

    def save(self, path) -> None:
        pygame.image.save(self.app.screen, str(path))

    # --- shortcuts ----------------------------------------------------------------
    @property
    def scene(self):
        return self.app.scene

    @property
    def log(self):
        return self.app.scene.log

    def start_game(self, kinds: list[str], seed: int, ai_delay: float | None = None, **kwargs) -> GameScreen:
        screen = GameScreen(self.app, SeatConfig(list(kinds)), seed, ai_delay=ai_delay, **kwargs)
        self.app.switch(screen)
        self.frame()
        return screen

    def button(self, name: str):
        return self.scene.buttons[name].rect

    def hand_rect(self, card):
        """Where a card of the viewer's hand is drawn this frame."""
        for entry in self.log.of("hand"):
            if entry.card == str(card):
                return entry.rect
        raise LookupError(f"{card} is not drawn in the hand")

    def attack_rect(self, index: int):
        return self.log.of("table_attack")[index].rect

    def quit(self) -> None:
        pygame.quit()


# --- playing through the UI with clicks ------------------------------------------------

def free_table_point(driver):
    """A point inside the table area that no card covers."""
    lay = driver.scene.layout(driver.app.screen)
    cards = [e.rect for e in driver.log.entries if e.kind in ("table_attack", "table_defence")]
    x, y, w, h = lay.table
    for py in range(y + h - 6, y, -12):
        for px in range(x + 6, x + w, 12):
            if not any(cx <= px < cx + cw and cy <= py < cy + ch for cx, cy, cw, ch in cards):
                return px, py
    raise LookupError("no free point on the table")


def perform(driver, action) -> None:
    """Carry out an engine action the way a person would: clicks only."""
    from durak_engine import actions as A
    if isinstance(action, (A.Attack, A.Transfer)):
        for card in action.cards:
            driver.click_corner(driver.hand_rect(card))
        driver.click(free_table_point(driver))
    elif isinstance(action, A.Defend):
        driver.click_corner(driver.hand_rect(action.card))
        driver.click_corner(driver.attack_rect(action.target))
    elif isinstance(action, A.Reveal):
        driver.click_corner(driver.hand_rect(action.card))
        driver.click_rect(driver.button("reveal"))
    elif isinstance(action, A.Pass):
        driver.click_rect(driver.button("pass"))
    elif isinstance(action, A.Take):
        driver.click_rect(driver.button("take"))


def play_by_clicks(driver, choose, on_frame=None, max_frames=20000) -> None:
    """Play the current game to the end. `choose(view, legal)` decides each human
    move, which is then made with clicks; handoff screens are confirmed by a click.
    `on_frame(driver)` is called after every frame for checks."""
    screen = driver.scene
    for _ in range(max_frames):
        if screen.game.over:
            return
        if screen.handoff_to is not None:
            driver.click((5, 5))
        elif screen.human_to_act:
            seat = screen.viewer
            before = len(screen.game.log)
            perform(driver, choose(screen.game.view(seat), screen.game.legal()))
            assert len(screen.game.log) > before, f"click play failed: {screen.message}"
        else:
            driver.frame()
        if on_frame:
            on_frame(driver)
    raise AssertionError("game did not finish")
