"""Text, buttons and the wording shown to players."""

import pygame

from durak_engine import actions as A
from durak_ui import config

_fonts: dict[int, pygame.font.Font] = {}


def reset_fonts() -> None:
    """Forget cached fonts (needed whenever pygame is restarted)."""
    _fonts.clear()


def font(size: int) -> pygame.font.Font:
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def draw_text(surface, text: str, rect, size: int = 26, colour=config.TEXT, align: str = "center", log=None,
              kind: str = "text") -> None:
    """Draw one line of text inside `rect` (x, y, w, h), and log it if a DrawLog is given."""
    image = font(size).render(text, True, colour)
    x, y, w, h = rect
    if align == "center":
        pos = (x + (w - image.get_width()) / 2, y + (h - image.get_height()) / 2)
    else:
        pos = (x + 4, y + (h - image.get_height()) / 2)
    surface.blit(image, pos)
    if log is not None:
        log.add(kind, rect, text=text)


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


# --- wording ---------------------------------------------------------------------------

REASON_TEXT = {
    A.NOT_YOUR_TURN: "It isn't your move.",
    A.NOT_ELIGIBLE: "You can't add cards to this attack.",
    A.EMPTY_ACTION: "Pick one or more cards first.",
    A.CARD_NOT_IN_HAND: "You don't hold that card.",
    A.MIXED_RANKS: "An opening attack must be one rank.",
    A.RANK_NOT_IN_PLAY: "That rank isn't on the table.",
    A.NO_SUCH_ATTACK: "There's no attack there.",
    A.ALREADY_DEFENDED: "That attack is already beaten.",
    A.DOES_NOT_BEAT: "That card doesn't beat it.",
    A.DEFENCE_STARTED: "You can't pass the attack on after defending.",
    A.NOT_TRUMP: "Only a trump can be revealed.",
    A.NO_NEXT_DEFENDER: "Nobody can take the attack.",
    A.GAME_OVER: "The game is over.",
}


def reason_text(reason: str) -> str:
    return f"{REASON_TEXT.get(reason, 'Not allowed.')} ({reason})"


def describe(action, labels: list[str]) -> str:
    """One line describing an action, e.g. 'AI 2 attacks with 7♠ 7♦'."""
    who = labels[action.seat]
    if isinstance(action, A.Attack):
        return f"{who} plays {' '.join(c.label() for c in action.cards)}"
    if isinstance(action, A.Pass):
        return f"{who} passes"
    if isinstance(action, A.Defend):
        return f"{who} beats with {action.card.label()}"
    if isinstance(action, A.Take):
        return f"{who} takes the cards"
    if isinstance(action, A.Transfer):
        return f"{who} passes the attack on with {' '.join(c.label() for c in action.cards)}"
    if isinstance(action, A.Reveal):
        return f"{who} shows {action.card.label()} and passes the attack on"
    return ""
