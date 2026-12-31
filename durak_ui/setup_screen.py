"""Quick-play seat setup (S-14.1, T-14.1.2).

Pick 2-8 seats, set each seat to Human or AI (or use a preset), then Start.
A setup that cannot start (no human) shows why instead of starting.
"""

import random

import pygame

from durak_ui import config
from durak_ui.esc_menu import EscMenu
from durak_ui.seats import HUMAN, SeatConfig
from durak_ui.widgets import Button, draw_text


class SetupScreen:
    def __init__(self, app, on_back=None):
        self.app = app
        self.on_back = on_back                      # where "Back" goes (the main menu)
        self.seats = SeatConfig.one_human(4)
        self.message = ""
        self.buttons: dict[str, Button] = {}
        self.log = None
        self.layout_buttons()
        self.esc_menu = EscMenu([("back", "Back", self.go_back)])

    def go_back(self) -> None:
        if self.on_back:
            self.on_back()
        else:
            from durak_ui.menu import MainMenuScreen   # imported here to avoid a cycle
            self.app.switch(MainMenuScreen(self.app))

    def layout_buttons(self) -> None:
        w, h = self.app.screen.get_size()
        cx = w // 2
        b = {"fewer": Button("fewer", "-", (cx - 150, 110, 50, 40)),
             "more": Button("more", "+", (cx + 100, 110, 50, 40)),
             "preset_ai": Button("preset_ai", "1 human + AI", (cx - 250, 170, 230, 40)),
             "preset_humans": Button("preset_humans", "All human", (cx + 20, 170, 230, 40)),
             "start": Button("start", "Start", (cx - 80, h - 90, 160, 46))}
        if self.on_back:
            b["back"] = Button("back", "Back", (20, h - 70, 110, 40))
        for seat in range(self.seats.seats):
            col, row = divmod(seat, 4)
            b[f"seat{seat}"] = Button(f"seat{seat}", "", (cx - 270 + col * 280, 240 + row * 56, 260, 44))
        self.buttons = b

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
        if name == "fewer":
            self.seats.resize(self.seats.seats - 1)
        elif name == "more":
            self.seats.resize(self.seats.seats + 1)
        elif name == "preset_ai":
            self.seats = SeatConfig.one_human(self.seats.seats)
        elif name == "preset_humans":
            self.seats = SeatConfig.all_human(self.seats.seats)
        elif name.startswith("seat"):
            self.seats.toggle(int(name[4:]))
        elif name == "back" and self.on_back:
            self.on_back()
            return
        elif name == "start":
            self.start()
            return
        self.layout_buttons()

    def start(self) -> None:
        problem = self.seats.problem()
        if problem:
            self.message = problem
            return
        from durak_ui.game_screen import GameScreen    # imported here to avoid a cycle
        seed = random.randrange(1_000_000)
        back = self.on_back or (lambda: self.app.switch(SetupScreen(self.app)))
        # No on_finish here: quick play ends on the game-over panel (S-15.1) and
        # the player leaves it with Menu. on_finish is the run layer's hook (E-05).
        self.app.switch(GameScreen(self.app, SeatConfig(list(self.seats.kinds)), seed, on_quit=back))

    def update(self, now: float) -> None:
        pass

    def draw(self, surface) -> None:
        surface.fill(config.BACKGROUND)
        w, _ = surface.get_size()
        draw_text(surface, "Quick play", (0, 30, w, 50), 48)
        draw_text(surface, f"Seats: {self.seats.seats}", (w // 2 - 100, 110, 200, 40), 32)
        labels = self.seats.labels()
        for seat in range(self.seats.seats):
            button = self.buttons[f"seat{seat}"]
            kind = "Human" if self.seats.kinds[seat] == HUMAN else "AI"
            button.label = f"Seat {seat + 1}: {kind} ({labels[seat]})"
        for button in self.buttons.values():
            button.draw(surface)
        if self.esc_menu.open:
            self.esc_menu.draw(surface, None)
        if self.message:
            draw_text(surface, self.message, (0, surface.get_height() - 140, w, 30), 26, config.WARNING)