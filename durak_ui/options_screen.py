"""Options screen (S-15.4, T-15.4.1): AI pacing and window size.

Reached from the main menu and from a match's pause menu. Both changes apply
at once: the game screen reads `app.ai_delay` on every action, so a delay set
mid-match takes effect on the next one, and the window size re-creates the
surface through `App.resize` (S-12.9 keeps whatever size the window manager
gives, so this only sets the starting size).

Nothing is written to disk. There is no profile store on this branch, so the
options last for the session; T-15.4.2 (saved per profile) waits for the save
layer in E-05.
"""

from __future__ import annotations

import pygame

from durak_ui import config
from durak_ui.drawlog import DrawLog
from durak_ui.esc_menu import EscMenu
from durak_ui.widgets import Button, draw_text

DELAY_STEP = 0.1
SIZES = [(1024, 640), (1280, 720), (1600, 900), (1920, 1080)]


class OptionsScreen:
    def __init__(self, app, on_back=None):
        self.app = app
        self.on_back = on_back                      # where "Back" goes
        self.log = DrawLog()
        self.message = ""
        self.buttons: dict[str, Button] = {}
        self.size_index = self._nearest_size()
        self.layout_buttons()
        self.esc_menu = EscMenu([("back", "Back", self.go_back)])

    def _nearest_size(self) -> int:
        """The preset closest to the size the window is already."""
        w, h = self.app.screen.get_size()
        best = 0
        for i, (sw, sh) in enumerate(SIZES):
            if abs(sw - w) + abs(sh - h) < abs(SIZES[best][0] - w) + abs(SIZES[best][1] - h):
                best = i
        return best

    def layout_buttons(self) -> None:
        w, h = self.app.screen.get_size()
        cx = w // 2
        self.buttons = {
            "delay_down": Button("delay_down", "-", (cx - 230, 210, 56, 46)),
            "delay_up": Button("delay_up", "+", (cx + 174, 210, 56, 46)),
            "size_down": Button("size_down", "-", (cx - 230, 330, 56, 46)),
            "size_up": Button("size_up", "+", (cx + 174, 330, 56, 46)),
            "back": Button("back", "Back", (cx - 90, h - 110, 180, 48)),
        }

    def handle_event(self, event) -> None:
        if self.esc_menu.open:
            self.esc_menu.handle(event)
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.esc_menu.toggle()
            return
        if event.type == pygame.VIDEORESIZE:
            self.layout_buttons()
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        for name, button in self.buttons.items():
            if button.hit(event.pos):
                self.press(name)
                return

    def press(self, name: str) -> None:
        self.message = ""
        if name == "delay_down":
            self.set_delay(self.app.ai_delay - DELAY_STEP)
        elif name == "delay_up":
            self.set_delay(self.app.ai_delay + DELAY_STEP)
        elif name == "size_down":
            self.set_size(self.size_index - 1)
        elif name == "size_up":
            self.set_size(self.size_index + 1)
        elif name == "back":
            self.go_back()
            return
        self.layout_buttons()

    def set_delay(self, seconds: float) -> None:
        self.app.ai_delay = config.clamp_ai_delay(round(seconds, 2))

    def set_size(self, index: int) -> None:
        self.size_index = max(0, min(len(SIZES) - 1, index))
        w, h = SIZES[self.size_index]
        self.app.resize(w, h)

    def go_back(self) -> None:
        if self.on_back:
            self.on_back()
        else:
            from durak_ui.menu import MainMenuScreen    # imported here to avoid a cycle
            self.app.switch(MainMenuScreen(self.app))

    def update(self, now: float) -> None:
        pass

    def draw(self, surface) -> None:
        self.log.clear()
        surface.fill(config.BACKGROUND)
        w, h = surface.get_size()
        draw_text(surface, "Options", (0, 60, w, 60), 52, log=self.log, kind="title")
        cx = w // 2
        draw_text(surface, f"AI delay: {self.app.ai_delay:.1f} s",
                  (cx - 210, 210, 420, 46), 30, log=self.log, kind="delay")
        sw, sh = SIZES[self.size_index]
        draw_text(surface, f"Window: {sw} x {sh}",
                  (cx - 210, 330, 420, 46), 30, log=self.log, kind="size")
        for button in self.buttons.values():
            button.draw(surface, self.log)
        if self.esc_menu.open:
            self.esc_menu.draw(surface, self.log)
        if self.message:
            draw_text(surface, self.message, (0, h - 60, w, 30), 24, config.WARNING,
                      log=self.log, kind="message")