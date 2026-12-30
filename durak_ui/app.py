"""Application window, screen switching and the main loop.

The loop is split into `App.step(events)` so tests can drive the game one
frame at a time by injecting pygame events (no real display needed).
Each screen object has handle_event(event), update(now) and draw(surface).
"""

import time

import pygame

from durak_ui import config
from durak_ui.cards_art import CardArt
from durak_ui.widgets import reset_fonts


def clamp_size(width: int, height: int) -> tuple[int, int]:
    """Keep a requested window size at or above the minimum."""
    min_w, min_h = config.MIN_WINDOW_SIZE
    return max(width, min_w), max(height, min_h)


class App:
    """Owns the window, the card pictures and the current screen."""

    def __init__(self, size=config.WINDOW_SIZE, ai_delay: float = config.AI_DELAY, start=None):
        # Only display and font are started: the game has no audio (R-17).
        pygame.display.init()
        pygame.font.init()
        reset_fonts()
        self.screen = pygame.display.set_mode(clamp_size(*size), pygame.RESIZABLE)
        pygame.display.set_caption(config.WINDOW_TITLE)
        self.running = True
        self.ai_delay = config.clamp_ai_delay(ai_delay)
        self.art = CardArt()
        self.scene = None
        self.visited: list[str] = []                   # names of screens shown, in order
        self.switch(start(self) if start else self.first_screen())

    def first_screen(self):
        from durak_ui.menu import MainMenuScreen       # imported here to avoid a cycle
        return MainMenuScreen(self)

    def switch(self, scene) -> None:
        self.scene = scene
        self.visited.append(type(scene).__name__)

    @staticmethod
    def now() -> float:
        return time.monotonic()

    def handle_event(self, event) -> None:
        if event.type == pygame.QUIT:
            # Close button (or an injected QUIT): end the loop cleanly.
            self.running = False
        elif event.type == pygame.VIDEORESIZE:
            # Re-create the surface at the new size, never below the minimum.
            self.resize(event.w, event.h)

    def resize(self, width: int, height: int) -> None:
        """Re-create the window surface at a new size (S-12.9, S-15.4).

        Used by the window manager's resize and by the Options screen; the
        size is never taken below config.MIN_WINDOW_SIZE.
        """
        self.screen = pygame.display.set_mode(clamp_size(width, height), pygame.RESIZABLE)

    def step(self, events) -> bool:
        """Process one frame. Returns False once the app should exit."""
        for event in events:
            self.handle_event(event)
            if self.running and self.scene:
                self.scene.handle_event(event)
        if self.running and self.scene:
            self.scene.update(self.now())
            self.scene.draw(self.screen)
        return self.running


def run(quit_after: float | None = None) -> int:
    """Open the window and loop until it is closed. Returns the exit code.

    quit_after: testing aid; post a QUIT event after this many seconds.
    """
    app = App()
    clock = pygame.time.Clock()
    start = pygame.time.get_ticks()
    while True:
        if quit_after is not None and pygame.time.get_ticks() - start >= quit_after * 1000:
            pygame.event.post(pygame.event.Event(pygame.QUIT))
        if not app.step(pygame.event.get()):
            break
        pygame.display.flip()
        clock.tick(config.FPS)
    pygame.quit()
    return 0