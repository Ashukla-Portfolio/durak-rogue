"""Text, buttons and the wording shown to players.

The move wording names the seat and the action in one line ("You lead AS",
"AI 1 takes the cards"). Illegal-move feedback is built by the game screen
from the engine's own refusal (Game.apply raises ValueError), so there are
no reason codes here - the old delivery's REASON_TEXT table belonged to the
old engine's error codes, which this branch's engine does not have.
"""

from __future__ import annotations

import pygame

from durak_engine.actions import (
    Add,
    Defend,
    Lead,
    PassOffer,
    RevealTransfer,
    Take,
    Transfer,
    TrumpTransfer,
)
from durak_ui import config

_fonts: dict[int, pygame.font.Font] = {}


def reset_fonts() -> None:
    """Forget cached fonts (needed whenever pygame is restarted)."""
    _fonts.clear()


def font(size: int) -> pygame.font.Font:
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def draw_text(surface, text: str, rect, size: int = 26, colour=config.TEXT, align: str = "center",
              log=None, kind: str = "text", seat=None) -> None:
    """Draw one line of text inside `rect` (x, y, w, h), and log it if a DrawLog is given."""
    image = font(size).render(text, True, colour)
    x, y, w, h = rect
    if align == "center":
        pos = (x + (w - image.get_width()) / 2, y + (h - image.get_height()) / 2)
    else:
        pos = (x + 4, y + (h - image.get_height()) / 2)
    surface.blit(image, pos)
    if log is not None:
        log.add(kind, rect, text=text, seat=seat)


class Button:
    def __init__(self, name: str, label: str, rect):
        self.name, self.label, self.rect = name, label, pygame.Rect(rect)

    def hit(self, pos) -> bool:
        return self.rect.collidepoint(pos)

    def draw(self, surface, log=None) -> None:
        hover = self.rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(surface, config.BUTTON_HOVER if hover else config.BUTTON, self.rect, border_radius=8)
        pygame.draw.rect(surface, config.TEXT_DIM, self.rect, width=1, border_radius=8)
        draw_text(surface, self.label, self.rect, 26)
        if log is not None:
            log.add("button", self.rect, text=self.label, mark=self.name)


_TRANSFER_KIND = {
    Transfer: "discards",
    TrumpTransfer: "discards trump",
    RevealTransfer: "reveals trump",
}


def describe_action(action, seat: int, labels: list[str]) -> str:
    """One line naming the seat and the move, e.g. 'You lead AS' or 'AI 1 beats
    the attack #0 with KH'. Actions carry no seat (the phase decides it), so
    the caller passes the seat that played."""
    who = labels[seat]
    you = who == "You"

    def verb(base: str) -> str:
        if you:
            return base
        return base + "es" if base.endswith(("s", "x", "z", "ch", "sh")) else base + "s"

    if isinstance(action, Lead):
        return f"{who} {verb('lead')} {action.card}"
    if isinstance(action, Add):
        return f"{who} {verb('add')} {action.card}"
    if isinstance(action, PassOffer):
        return f"{who} {verb('pass')} the offer"
    if isinstance(action, Defend):
        return f"{who} {verb('beat')} the attack #{action.target} with {action.card}"
    if isinstance(action, Take):
        return f"{who} {verb('take')} the cards"
    if isinstance(action, tuple(_TRANSFER_KIND)):
        kind = _TRANSFER_KIND[type(action)]
        return f"{who} {verb('pass')} on to seat {action.to} ({kind} {action.card})"
    return repr(action)  # pragma: no cover