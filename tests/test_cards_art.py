"""Card art checks (T-12.1.1): every face and the back draw at any size,
the cache hands out the same surface, and the sheet lays out 52 + 1."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from durak_engine.cards import ALL_SUITS, Card, Rank, Suit
from durak_ui import cards_art
from durak_ui.cards_art import (
    CardArt,
    all_faces,
    contact_sheet,
    corner_size,
    draw_back,
    draw_face,
    draw_suit,
    rank_text,
)

pygame.font.init()


def test_all_52_faces_draw_at_several_sizes():
    faces = all_faces()
    assert len(faces) == 52
    assert len(set(faces)) == 52
    for width in (44, 80, 96):
        height = int(width * cards_art.CARD_RATIO)
        for card in faces:
            surf = draw_face(card, width, height)
            assert surf.get_size() == (width, height)


def test_rank_text():
    assert rank_text(Rank.R7) == "7"
    assert rank_text(Rank.R10) == "10"
    assert rank_text(Rank.RJ) == "J"
    assert rank_text(Rank.RQ) == "Q"
    assert rank_text(Rank.RK) == "K"
    assert rank_text(Rank.RA) == "A"


def test_suit_colours():
    assert cards_art.suit_colour(Suit.HEARTS) == cards_art.RED
    assert cards_art.suit_colour(Suit.DIAMONDS) == cards_art.RED
    assert cards_art.suit_colour(Suit.CLUBS) == cards_art.BLACK
    assert cards_art.suit_colour(Suit.SPADES) == cards_art.BLACK


def test_draw_suit_all_suits():
    surf = pygame.Surface((40, 40))
    for suit in ALL_SUITS:
        draw_suit(surf, suit, (20, 20), 18)


def test_card_art_caches():
    art = CardArt()
    card = Card(Suit.SPADES, Rank.RA)
    first = art.face(card, 60, 84)
    assert art.face(card, 60, 84) is first
    assert art.face(card, 44, 62) is not first
    assert art.back(60, 84) is art.back(60, 84)


def test_back_and_corner():
    surf = draw_back(50, 70)
    assert surf.get_size() == (50, 70)
    cw, ch = corner_size(80, 112)
    assert 0 < cw < 80 and 0 < ch < 112


def test_contact_sheet():
    art = CardArt()
    sheet = contact_sheet(art, 80)
    height = int(80 * cards_art.CARD_RATIO)
    gap = 8
    assert sheet.get_size() == (13 * (80 + gap) + gap, 5 * (height + gap) + gap)