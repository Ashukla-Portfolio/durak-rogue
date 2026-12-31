"""Main menu (S-15.3, T-15.3.1): Start run, Quick play, Quit.

Quick play  -> seat setup, the only way to reach hot-seat games
Start run   -> deferred on this branch: the run flow belongs to E-05 (run
               & encounter structure), so the button says so instead of
               pretending to start a run
Quit        -> closes the app (exit code 0)
"""

import pygame

from durak_ui import config
from durak_ui.drawlog import DrawLog
from durak_ui.esc_menu import EscMenu
from durak_ui.setup_screen import SetupScreen
from durak_ui.widgets import Button, draw_text


class MainMenuScreen:
    def __init__(self, app):
        self.app = app
        self.buttons: dict[str, Button] = {}
        self.log = DrawLog()
        self.message = ""
        self.esc_menu = EscMenu(self.esc_entries())

    def back_here(self) -> None:
        self.app.switch(MainMenuScreen(self.app))

    def press(self, name: str) -> None:
        self.message = ""
        if name == "start_run":
            self.message = "Runs arrive with E-05 (run & encounter structure)."
        elif name == "quick_play":
            self.app.switch(SetupScreen(self.app, on_back=self.back_here))
        elif name == "options":
            from durak_ui.options_screen import OptionsScreen   # imported here to avoid a cycle
            self.app.switch(OptionsScreen(self.app, on_back=self.back_here))
        elif name == "quit":
            self.app.running = False

    def handle_event(self, event) -> None:
        if self.esc_menu.open:
            self.esc_menu.handle(event)
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.esc_menu.toggle()
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for name, button in self.buttons.items():
                if button.hit(event.pos):
                    self.press(name)
                    return

    def esc_entries(self) -> list:
        return [("options", "Options", self.open_options), ("quit", "Quit", self.quit)]

    def open_options(self) -> None:
        from durak_ui.options_screen import OptionsScreen   # avoid a cycle
        self.app.switch(OptionsScreen(self.app, on_back=self.back_here))

    def quit(self) -> None:
        self.app.running = False

    def update(self, now: float) -> None:
        pass

    def draw(self, surface) -> None:
        self.log.clear()
        surface.fill(config.BACKGROUND)
        w, h = surface.get_size()
        draw_text(surface, "durak-rogue", (0, h // 2 - 190, w, 70), 72, log=self.log, kind="title")
        draw_text(surface, "Survive as many games as you can. Don't be the durak.",
                  (0, h // 2 - 120, w, 30), 26, config.TEXT_DIM)
        labels = {"start_run": "Start run (soon)", "quick_play": "Quick play",
                  "options": "Options", "quit": "Quit"}
        self.buttons = {}
        for i, (name, label) in enumerate(labels.items()):
            self.buttons[name] = Button(name, label, (w // 2 - 120, h // 2 - 40 + i * 70, 240, 52))
            self.buttons[name].draw(surface, self.log)
        if self.esc_menu.open:
            self.esc_menu.draw(surface, self.log)
        if self.message:
            draw_text(surface, self.message, (0, h // 2 + 190, w, 30), 24, config.WARNING,
                      log=self.log, kind="message")