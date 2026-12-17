"""Application window and main loop.

The loop is split into `App.step(events)` so tests can drive the game one
frame at a time by injecting pygame events (no real display needed).
"""

import pygame

from durak_ui import config


def clamp_size(width: int, height: int) -> tuple[int, int]:
    """Keep a requested window size at or above the minimum."""
    min_w, min_h = config.MIN_WINDOW_SIZE
    return max(width, min_w), max(height, min_h)


class App:
    """Owns the window and reacts to window-level events."""

    def __init__(self, size=config.WINDOW_SIZE):
        # Only display and font are started: the game has no audio (R-17).
        pygame.display.init()
        pygame.font.init()
        self.screen = pygame.display.set_mode(clamp_size(*size), pygame.RESIZABLE)
        pygame.display.set_caption(config.WINDOW_TITLE)
        self.running = True

    def handle_event(self, event) -> None:
        if event.type == pygame.QUIT:
            # Close button (or an injected QUIT): end the loop cleanly.
            self.running = False
        elif event.type == pygame.VIDEORESIZE:
            # Re-create the surface at the new size, never below the minimum.
            self.screen = pygame.display.set_mode(clamp_size(event.w, event.h), pygame.RESIZABLE)

    def draw(self) -> None:
        self.screen.fill(config.BACKGROUND)

    def step(self, events) -> bool:
        """Process one frame. Returns False once the app should exit."""
        for event in events:
            self.handle_event(event)
        if self.running:
            self.draw()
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
