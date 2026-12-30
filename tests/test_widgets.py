"""Widgets: the move wording for every action type, button hit-testing and
the DrawLog integration of draw_text/Button (E-04 support)."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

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
from durak_engine.cards import Card, Rank, Suit
from durak_ui.drawlog import DrawLog
from durak_ui.widgets import Button, describe_action, draw_text

pygame.font.init()
pygame.display.init()  # Button.draw hover-checks the mouse position

CARD = Card(Suit.SPADES, Rank.RA)
LABELS = ["You", "AI 1"]


def test_describe_action_you_and_ai():
    assert describe_action(Lead(CARD), 0, LABELS) == "You lead AS"
    assert describe_action(Lead(CARD), 1, LABELS) == "AI 1 leads AS"
    assert describe_action(Add(CARD), 0, LABELS) == "You add AS"
    assert describe_action(Add(CARD), 1, LABELS) == "AI 1 adds AS"
    assert describe_action(PassOffer(), 0, LABELS) == "You pass the offer"
    assert describe_action(PassOffer(), 1, LABELS) == "AI 1 passes the offer"
    assert describe_action(Defend(CARD, 2), 0, LABELS) == "You beat the attack #2 with AS"
    assert describe_action(Take(), 0, LABELS) == "You take the cards"
    assert describe_action(Take(), 1, LABELS) == "AI 1 takes the cards"


def test_describe_action_transfers():
    assert describe_action(Transfer(CARD, 2), 0, LABELS) == "You pass on to seat 2 (discards AS)"
    assert describe_action(TrumpTransfer(CARD, 1), 1, LABELS) == "AI 1 passes on to seat 1 (discards trump AS)"
    assert describe_action(RevealTransfer(CARD, 1), 0, LABELS) == "You pass on to seat 1 (reveals trump AS)"


def test_button_hit_and_draw_log():
    log = DrawLog()
    button = Button("take", "Take", (10, 10, 100, 40))
    assert button.hit((50, 30))
    assert not button.hit((200, 30))
    surf = pygame.Surface((300, 100))
    button.draw(surf, log)
    assert log.of("button")[0].text == "Take"
    assert log.of("button")[0].mark == "take"


def test_draw_text_logs():
    log = DrawLog()
    surf = pygame.Surface((300, 60))
    draw_text(surf, "Trump: Hearts", (0, 0, 300, 30), 24, log=log, kind="trump")
    assert log.of("trump")[0].text == "Trump: Hearts"