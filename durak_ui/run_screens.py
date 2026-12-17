"""Run flow in the UI (E-05): encounter after encounter until the player is durak.

RunFlow owns a durak_run.Run and moves between screens:
    GameScreen (encounter k) --player not durak--> EncounterClearedScreen --> next encounter
                             --player is durak--> RunSummaryScreen --> back to the menu
A run always has exactly one human (seat 0) and AI opponents (S-14.3).
"""

import random

import pygame

from durak_run.run import ENDED, PLAYER_SEAT, Run
from durak_ui import config
from durak_ui.game_screen import GameScreen
from durak_ui.seats import AI, HUMAN, SeatConfig
from durak_ui.widgets import Button, draw_text


def run_seats(opponents: int) -> SeatConfig:
    """The fixed seat configuration for a run encounter: 1 human + AI (S-14.3)."""
    return SeatConfig([HUMAN] + [AI] * opponents)


class RunFlow:
    def __init__(self, app, seed: int | None = None, on_exit=None):
        self.app = app
        self.run = Run(random.randrange(1_000_000) if seed is None else seed)
        self.on_exit = on_exit or (lambda: None)       # back to the main menu
        self.game_screen: GameScreen | None = None
        self.next_encounter()

    def next_encounter(self) -> None:
        encounter = self.run.start_encounter()
        info = f"Encounter {encounter.number}  |  Score {self.run.score}"
        self.game_screen = GameScreen(self.app, run_seats(encounter.opponents), encounter.seed,
                                      on_finish=self.encounter_finished, info=info,
                                      on_quit=self.on_exit)       # abandoning scores nothing
        self.app.switch(self.game_screen)

    def encounter_finished(self, durak: int) -> None:
        self.run.finish_encounter(player_was_durak=(durak == PLAYER_SEAT))
        if self.run.state == ENDED:
            self.app.switch(RunSummaryScreen(self.app, self.run, self.on_exit))
        else:
            self.app.switch(EncounterClearedScreen(self.app, self))


class _MessageScreen:
    """A full-screen message with one button."""

    def __init__(self, app, lines: list[str], button_label: str, on_click):
        self.app, self.lines, self.on_click = app, lines, on_click
        self.button_label = button_label
        self.log = None
        self.buttons: dict[str, Button] = {}

    def handle_event(self, event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if "continue" in self.buttons and self.buttons["continue"].hit(event.pos):
                self.on_click()

    def update(self, now: float) -> None:
        pass

    def draw(self, surface) -> None:
        from durak_ui.drawlog import DrawLog
        self.log = DrawLog()
        surface.fill(config.BACKGROUND)
        w, h = surface.get_size()
        for i, line in enumerate(self.lines):
            draw_text(surface, line, (0, h // 2 - 120 + i * 46, w, 44), 44 if i == 0 else 32,
                      log=self.log, kind="summary")
        self.buttons = {"continue": Button("continue", self.button_label, (w // 2 - 90, h - 120, 180, 48))}
        self.buttons["continue"].draw(surface, self.log)


class EncounterClearedScreen(_MessageScreen):
    def __init__(self, app, flow: RunFlow):
        run = flow.run
        survived = run.history[-1].number
        upcoming = run.schedule[min(survived + 1, len(run.schedule)) - 1]
        lines = [f"Encounter {survived} survived!",
                 f"Score: {run.score}",
                 f"Next encounter: {upcoming} opponent{'s' if upcoming > 1 else ''}"]
        super().__init__(app, lines, "Continue", flow.next_encounter)


class RunSummaryScreen(_MessageScreen):
    """S-16.3: seed, score (encounters survived) and the final encounter's opponent count."""

    def __init__(self, app, run: Run, on_exit):
        info = run.summary()
        lines = ["Run over: you are the durak",
                 f"Seed: {info['seed']}",
                 f"Score: {info['score']} encounters survived",
                 f"Final encounter: {info['final_opponents']} opponent{'s' if info['final_opponents'] > 1 else ''}"]
        super().__init__(app, lines, "Back to menu", on_exit)
        self.summary = info
