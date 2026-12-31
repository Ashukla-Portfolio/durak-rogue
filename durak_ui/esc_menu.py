"""The Esc menu (S-15.5, T-15.5.1, T-15.5.2): one menu, on every screen.

Esc opens it everywhere rather than doing something different per screen -
previously it toggled the pause on the table, went back on Options and did
nothing on the main menu. The entries depend on where you are; each is a
(name, label, callback) triple and the menu calls the callback.

Collection is not an entry here. S-15.6 lists it, but there is no Collection
screen on this branch, so adding it would mean a button that does nothing.
"""

from __future__ import annotations

import pygame

from durak_ui import config
from durak_ui.drawlog import DrawLog
from durak_ui.widgets import Button, draw_text

WIDTH = 300                 # the menu's width; its height follows the entry count
ROW = 56


class EscMenu:
    """A small overlay of buttons, drawn over whatever screen owns it."""

    def __init__(self, entries: list, size=None):
        self.entries = entries                  # [(name, label, callback)]
        self.open = False
        self.buttons: dict[str, Button] = {}
        # The box is laid out on demand: a click can arrive before the menu has
        # ever been drawn, and reading self.box then would raise.
        self.size = size or config.WINDOW_SIZE
        self.box = None

    # -- state -----------------------------------------------------------------
    def toggle(self) -> None:
        self.open = not self.open

    def close(self) -> None:
        self.open = False

    # -- geometry ----------------------------------------------------------------
    def layout(self, size) -> None:
        w, h = size
        self.size = (w, h)
        top = h // 2 - (len(self.entries) * ROW) // 2
        self.box = (w // 2 - WIDTH // 2, top - 56, WIDTH, len(self.entries) * ROW + 96)
        self.buttons = {}
        for i, (name, label, _cb) in enumerate(self.entries):
            self.buttons[name] = Button(name, label,
                                        (w // 2 - WIDTH // 2 + 24, top + i * ROW,
                                         WIDTH - 48, ROW - 8))

    def hit(self, pos) -> str | None:
        """The name of the button under a click, if any."""
        self._ensure()
        for name, button in self.buttons.items():
            if button.hit(pos):
                return name
        return None

    def _ensure(self) -> None:
        """Lay out on demand, so a click before the first draw still works."""
        if self.box is None:
            self.layout(self.size)

    def outside(self, pos) -> bool:
        """True when a click landed off the menu, which closes it."""
        self._ensure()
        return not (self.box[0] <= pos[0] <= self.box[0] + self.box[2]
                    and self.box[1] <= pos[1] <= self.box[1] + self.box[3])

    # -- events ------------------------------------------------------------------
    def handle(self, event) -> bool:
        """Consume an event. Returns True when this menu dealt with it."""
        if not self.open:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.close()
                return True
            return True                         # swallow keys while the menu is up
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return False
        name = self.hit(event.pos)
        if name is not None:
            for entry_name, _label, callback in self.entries:
                if entry_name == name:
                    self.close()
                    callback()
                    return True
            return True
        if self.outside(event.pos):
            self.close()
            return True
        return True

    # -- drawing -------------------------------------------------------------------
    def draw(self, surface, log: DrawLog) -> None:
        if not self.open:
            return
        w, h = surface.get_size()
        self.layout((w, h))
        veil = pygame.Surface((w, h), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        surface.blit(veil, (0, 0))
        x, y, bw, bh = self.box
        pygame.draw.rect(surface, config.PANEL, (x, y, bw, bh), border_radius=14)
        pygame.draw.rect(surface, config.HIGHLIGHT, (x, y, bw, bh), width=2, border_radius=14)
        draw_text(surface, "Menu", (x, y + 14, bw, 40), 30, config.HIGHLIGHT,
                  log=log, kind="overlay")
        for name, button in self.buttons.items():
            button.draw(surface, log)