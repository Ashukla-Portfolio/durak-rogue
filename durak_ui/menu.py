"""Main menu (S-15.3): Start run, Quick play, Quit.

Start run   -> a run (encounter 1, one AI opponent); always 1 human (S-14.3)
Quick play  -> seat setup, the only way to reach hot-seat games
Quit        -> closes the app (exit code 0)
"""

import pygame

from durak_ui import config
from durak_ui.drawlog import DrawLog
from durak_ui.run_screens import RunFlow
from durak_ui.setup_screen import SetupScreen
from durak_ui.widgets import Button, draw_text


class MainMenuScreen:
    def __init__(self, app):
        self.app = app
        self.buttons: dict[str, Button] = {}
        self.log = DrawLog()

    def back_here(self) -> None:
        self.app.switch(MainMenuScreen(self.app))

    def press(self, name: str) -> None:
        if name == "start_run":
            RunFlow(self.app, on_exit=self.back_here)          # switches to encounter 1
        elif name == "quick_play":
            self.app.switch(SetupScreen(self.app, on_back=self.back_here))
        elif name == "quit":
            self.app.running = False

    def handle_event(self, event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for name, button in self.buttons.items():
                if button.hit(event.pos):
                    self.press(name)
                    return

    def update(self, now: float) -> None:
        pass

    def draw(self, surface) -> None:
        self.log.clear()
        surface.fill(config.BACKGROUND)
        w, h = surface.get_size()
        draw_text(surface, "durak-rogue", (0, h // 2 - 190, w, 70), 72, log=self.log, kind="title")
        draw_text(surface, "Survive as many games as you can. Don't be the durak.",
                  (0, h // 2 - 120, w, 30), 26, config.TEXT_DIM)
        labels = {"start_run": "Start run", "quick_play": "Quick play", "quit": "Quit"}
        self.buttons = {}
        for i, (name, label) in enumerate(labels.items()):
            self.buttons[name] = Button(name, label, (w // 2 - 120, h // 2 - 40 + i * 70, 240, 52))
            self.buttons[name].draw(surface, self.log)
