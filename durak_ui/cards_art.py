"""Card pictures (T-12.1.1).

Cards are drawn in code: the rank in the corners and the suit shapes as
polygons (pygame's default font has no suit symbols). This rebuild ships
no card image assets - the old delivery's optional image folder is not
part of the Qwen-build branch - so every face is drawn procedurally and
cached by CardArt. Cards are durak_engine.cards.Card (a Suit and a Rank).
"""

from __future__ import annotations

import pygame

from durak_engine.cards import ALL_SUITS, Card, Rank, Suit

RED, BLACK = (200, 30, 40), (25, 25, 30)
FACE, EDGE = (250, 248, 240), (90, 90, 90)
BACK, BACK_LINE = (40, 70, 150), (110, 140, 220)
CARD_RATIO = 1.4               # height / width

_SUIT_CHAR = {Suit.CLUBS: "C", Suit.DIAMONDS: "D", Suit.HEARTS: "H", Suit.SPADES: "S"}
_RANK_TEXT = {11: "J", 12: "Q", 13: "K", 14: "A"}


def rank_text(rank: Rank) -> str:
    """The corner text of a rank: '10', 'J', 'Q', 'K', 'A'."""
    return _RANK_TEXT.get(int(rank), str(int(rank)))


def all_faces() -> list[Card]:
    """The 52 distinct faces (two-deck duplicates share a picture)."""
    return [Card(suit, rank) for suit in ALL_SUITS for rank in Rank]


def suit_colour(suit: Suit):
    return RED if suit in (Suit.HEARTS, Suit.DIAMONDS) else BLACK


def draw_suit(surface, suit: Suit, center, size: float) -> None:
    """Draw a suit symbol as simple shapes, `size` pixels tall."""
    x, y = center
    s = size / 2
    colour = suit_colour(suit)
    ch = _SUIT_CHAR[suit]
    if ch == "D":
        pygame.draw.polygon(surface, colour, [(x, y - s), (x + s * 0.75, y), (x, y + s), (x - s * 0.75, y)])
    elif ch == "H":
        r = s * 0.5
        pygame.draw.circle(surface, colour, (x - r * 0.95, y - s * 0.35), r)
        pygame.draw.circle(surface, colour, (x + r * 0.95, y - s * 0.35), r)
        pygame.draw.polygon(surface, colour, [(x - s * 0.95, y - s * 0.2), (x + s * 0.95, y - s * 0.2), (x, y + s)])
    elif ch == "S":
        r = s * 0.45
        pygame.draw.polygon(surface, colour, [(x, y - s), (x + s * 0.9, y + s * 0.2), (x - s * 0.9, y + s * 0.2)])
        pygame.draw.circle(surface, colour, (x - r * 0.95, y + s * 0.2), r)
        pygame.draw.circle(surface, colour, (x + r * 0.95, y + s * 0.2), r)
        pygame.draw.polygon(surface, colour, [(x, y + s * 0.2), (x + s * 0.35, y + s), (x - s * 0.35, y + s)])
    elif ch == "C":
        r = s * 0.42
        pygame.draw.circle(surface, colour, (x, y - s * 0.45), r)
        pygame.draw.circle(surface, colour, (x - s * 0.5, y + s * 0.1), r)
        pygame.draw.circle(surface, colour, (x + s * 0.5, y + s * 0.1), r)
        pygame.draw.polygon(surface, colour, [(x, y), (x + s * 0.35, y + s), (x - s * 0.35, y + s)])


def corner_size(width: int, height: int) -> tuple[int, int]:
    """The top-left index area (rank + suit) that must stay visible when cards overlap."""
    return int(width * 0.34), int(height * 0.40)


def draw_face(card: Card, width: int, height: int) -> pygame.Surface:
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    radius = max(3, width // 10)
    pygame.draw.rect(surface, FACE, surface.get_rect(), border_radius=radius)
    pygame.draw.rect(surface, EDGE, surface.get_rect(), width=1, border_radius=radius)
    colour = suit_colour(card.suit)
    font = pygame.font.Font(None, max(12, int(height * 0.24)))
    rank = font.render(rank_text(card.rank), True, colour)
    pad = max(2, width // 16)
    surface.blit(rank, (pad, pad))
    small = max(6, height * 0.13)
    draw_suit(surface, card.suit, (pad + rank.get_width() / 2, pad + rank.get_height() + small / 2 + 1), small)
    # Upside-down index in the opposite corner, and a big suit in the middle.
    flipped = pygame.transform.rotate(rank, 180)
    surface.blit(flipped, (width - pad - flipped.get_width(), height - pad - flipped.get_height()))
    draw_suit(surface, card.suit, (width * 0.56, height * 0.56), height * 0.32)
    return surface


def draw_back(width: int, height: int) -> pygame.Surface:
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    radius = max(3, width // 10)
    pygame.draw.rect(surface, BACK, surface.get_rect(), border_radius=radius)
    inner = surface.get_rect().inflate(-width // 6, -width // 6)
    pygame.draw.rect(surface, BACK_LINE, inner, width=2, border_radius=radius)
    for i in range(0, width + height, max(6, width // 8)):
        pygame.draw.line(surface, BACK_LINE, (inner.left + i, inner.top), (inner.left, inner.top + i), 1)
    surface.set_clip(None)
    return surface


class CardArt:
    """Hands out card surfaces at any size, cached."""

    def __init__(self) -> None:
        self.cache: dict = {}

    def face(self, card: Card, width: int, height: int) -> pygame.Surface:
        key = (card.suit, card.rank, width, height)
        if key not in self.cache:
            self.cache[key] = draw_face(card, width, height)
        return self.cache[key]

    def back(self, width: int, height: int) -> pygame.Surface:
        key = ("back", width, height)
        if key not in self.cache:
            self.cache[key] = draw_back(width, height)
        return self.cache[key]


def contact_sheet(art: CardArt, width: int = 80) -> pygame.Surface:
    """All 52 faces and the back on one sheet at 100% scale (T-12.1.2)."""
    height = int(width * CARD_RATIO)
    gap = 8
    sheet = pygame.Surface((13 * (width + gap) + gap, 5 * (height + gap) + gap))
    sheet.fill((22, 92, 56))
    for i, card in enumerate(all_faces()):
        row, col = divmod(i, 13)
        sheet.blit(art.face(card, width, height), (gap + col * (width + gap), gap + row * (height + gap)))
    sheet.blit(art.back(width, height), (gap, gap + 4 * (height + gap)))
    return sheet