"""F-12 table rendering: S-12.1 to S-12.4 (S-12.5 real-time pacing is in test_ui_realtime.py)."""

import pygame
import pytest

from durak_engine import actions as A
from durak_engine.cards import parse_card
from durak_engine.state import begin_turn
from durak_ui.cards_art import CardArt, CardAssetError, all_faces, contact_sheet, corner_size
from durak_ui.layout import Layout, overlaps
from durak_ui.seats import AI, HUMAN
from tests.turn_helpers import make, pass_round
from tests.ui_driver import UIDriver, perform

SIZES = ((800, 600), (1024, 768), (1280, 720), (1920, 1080))


@pytest.fixture
def driver():
    d = UIDriver((1280, 720))
    yield d
    d.quit()


def corner_hidden(rect, drawn_after) -> bool:
    cw, ch = corner_size(rect[2], rect[3])
    return any(overlaps((rect[0], rect[1], cw, ch), later) for later in drawn_after)


# --- S-12.1 / T-12.1.1, T-12.1.2 card pictures -------------------------------------------

def test_loader_gives_52_faces_and_a_back(driver):
    art = driver.app.art
    surfaces = [art.face(c, 80, 112) for c in all_faces()] + [art.back(80, 112)]
    assert len(surfaces) == 53 and all(s.get_size() == (80, 112) for s in surfaces)


def test_missing_assets_raise_a_named_error(driver, tmp_path):
    with pytest.raises(CardAssetError, match="missing card image"):
        CardArt(tmp_path)                                   # an empty image folder
    with pytest.raises(CardAssetError):
        driver.app.art.face(parse_card("2S")._replace(rank=1), 80, 112)


def test_every_face_has_ink_in_its_index_corner(driver):
    """Automated proxy for legibility: rank and suit really are drawn in the corner.
    The final judgement (T-12.1.2) is the owner's review of the contact sheet."""
    art = driver.app.art
    for card in all_faces():
        face = art.face(card, 80, 112)
        cw, ch = corner_size(80, 112)
        ink = sum(1 for x in range(3, cw) for y in range(3, ch) if sum(face.get_at((x, y))[:3]) < 450)
        assert ink >= 60, card


def test_contact_sheet_holds_53_images_at_full_size(driver):
    sheet = contact_sheet(driver.app.art, 80)
    assert sheet.get_size() == (13 * 88 + 8, 5 * (112 + 8) + 8)


# --- S-12.2 / T-12.2.1, T-12.2.2 layout for 2-8 seats ---------------------------------------

def test_seat_regions_and_areas_never_overlap_for_any_seat_count_or_window():
    for w, h in SIZES:
        for n in range(2, 9):
            areas = Layout(w, h, n, viewer=0).fixed_areas()
            names = list(areas)
            for i, a in enumerate(names):
                x, y, aw, ah = areas[a]
                assert x >= 0 and y >= 0 and x + aw <= w and y + ah <= h, (w, h, n, a)
                for b in names[i + 1:]:
                    if {a, b} != {"deck", "trump_card"}:
                        assert not overlaps(areas[a], areas[b]), (w, h, n, a, b)


def test_hand_and_table_cards_keep_their_corners_visible():
    for w, h in SIZES:
        lay = Layout(w, h, 8, viewer=0)
        for count in (6, 20, 40):
            rects = lay.hand_rects(count)
            assert all(not corner_hidden(r, rects[i + 1:]) for i, r in enumerate(rects))
        for count in (1, 10, 14):
            drawn = [r for pair in lay.pair_rects(count) for r in pair]
            attacks = [pair[0] for pair in lay.pair_rects(count)]
            for a in attacks:
                later = drawn[drawn.index(a) + 1:]
                assert not corner_hidden(a, later), (w, h, count)


@pytest.mark.parametrize("players", [2, 4, 6, 8])
def test_screen_shows_every_item_with_ten_cards_in_play(driver, tmp_path, players):
    screen = driver.start_game([HUMAN] + [AI] * (players - 1), seed=players, ai_delay=2.0)
    sevens = ["7S", "7D", "7C", "7H", "7S#2", "7D#2", "7C#2", "7H#2"]
    hands = [["2C", "3C"] for _ in range(players)]
    hands[1] = ["8S", "9D"] + ["4D"] * 6
    table = [{"attack": c, "by": 0} for c in sevens] + [{"attack": "8S", "by": 0}, {"attack": "8D", "by": 0}]
    screen.game.state = make(players, hands, trump="S", table=table, phase="defend", deck=20,
                             trump_card="KS")
    screen.game.state.deck[0] = parse_card("KS")
    driver.frame()
    log = driver.log
    for seat in range(1, players):
        assert any(e.seat == seat for e in log.of("opponent")), seat          # every other seat
        assert any(t.startswith(screen.labels[seat]) for t in log.texts())
    assert log.of("deck_count") and log.of("trump_card")[0].card == "KS"       # deck + face-up trump
    attacks = log.of("table_attack")
    assert len(attacks) == 10
    drawn = [e.rect for e in log.entries if e.kind in ("table_attack", "table_defence")]
    for e in attacks:
        assert not corner_hidden(e.rect, drawn[drawn.index(e.rect) + 1:])
    trump = log.of("trump_card")[0].rect
    assert not corner_hidden(trump, [e.rect for e in log.entries[log.entries.index(log.of("trump_card")[0]) + 1:]
                                     if e.card or e.kind == "deck"])
    driver.save(tmp_path / f"table_{players}.png")


def test_window_resizing_keeps_everything_on_screen(driver):
    driver.start_game([HUMAN, AI, AI, AI], seed=3, ai_delay=0.0)
    for w, h in ((800, 600), (1600, 900)):
        driver.resize(w, h)
        for entry in driver.log.entries:
            x, y, ew, eh = entry.rect
            assert x >= 0 and y >= 0 and x + ew <= w and y + eh <= h, entry


# --- S-12.3 / T-12.3.1 trump indicator and revealed marker ----------------------------------------

def test_trump_indicator_is_in_every_frame_of_a_game(driver):
    screen = driver.start_game([HUMAN, AI, AI], seed=5, ai_delay=0.0)
    from durak_ai.agents import HeuristicAgent
    agent = HeuristicAgent(1)
    frames = 0
    from tests.ui_driver import play_by_clicks

    def check(d):
        nonlocal frames
        frames += 1
        assert len(d.log.of("trump_indicator")) == 1
    play_by_clicks(driver, agent.act, on_frame=check)
    driver.press(pygame.K_ESCAPE)                         # game over: indicator still there
    assert driver.log.of("trump_indicator") and frames > 20


def test_revealed_marker_shows_for_each_of_5_reveals_and_clears_at_turn_end(driver):
    screen = driver.start_game([HUMAN, AI, AI, AI, AI], seed=1, ai_delay=2.0)
    sevens = ["7S", "7D", "7C", "7S#2", "7D#2"]
    screen.game.state = make(5, [sevens + ["2C"], ["7H", "3S"], ["4S"], ["5S"], ["6S"]], trump="H")
    game = screen.game
    shown = 0
    for seven in sevens:
        begin_turn(game.state, 0)
        game.play(A.Attack(0, (parse_card(seven),)))
        pass_round(game.state)
        game.play(A.Reveal(1, parse_card("7H")))
        driver.frame()
        markers = driver.log.of("revealed")
        assert [(e.seat, e.card) for e in markers] == [(1, "7H")]
        shown += 1
        pass_round(game.state)
        game.play(A.Take(game.state.defender))
        driver.frame()
        assert driver.log.of("revealed") == []                   # gone once the turn ended
    assert shown == 5


# --- S-12.4 / T-12.4.1 pairs and the cap indicator ----------------------------------------------

def eight_attack_screen(driver, defender_hand):
    screen = driver.start_game([AI, HUMAN, AI, AI, AI], seed=1, ai_delay=0.0)
    table = [{"attack": c, "by": 0} for c in ("7S", "7D", "7C", "7S#2", "7H", "7H#2")]
    table += [{"attack": c, "by": 2} for c in ("7D#2", "7C#2")]
    screen.game.state = make(5, [["2C"] * 6, defender_hand, ["3C", "4C", "5C"], ["2D"], ["3D"]],
                             trump="H", table=table, phase="defend", attacker=0)
    screen.viewer = 1
    driver.frame()
    return screen


def test_each_defence_is_drawn_on_its_attack_and_the_indicator_counts_six(driver):
    trumps = ["8H", "9H", "10H", "JH", "QH", "KH", "AH", "8H#2"]
    screen = eight_attack_screen(driver, list(trumps))
    turn = screen.game.state.turn
    assert "Defended 0 of 6" in driver.log.texts()
    for i in range(6):
        perform(driver, A.Defend(1, parse_card(trumps[i]), i))
        driver.frame()
        if screen.game.state.turn != turn:
            break
        assert f"Defended {i + 1} of 6" in driver.log.texts()
        for entry in driver.log.of("table_defence"):            # drawn on top of its own attack
            attack = next(a for a in driver.log.of("table_attack") if overlaps(a.rect, entry.rect))
            assert attack.rect[0] < entry.rect[0] and attack.rect[1] < entry.rect[1]
    assert screen.game.state.turn == turn + 1                     # 6th defence ended the turn


def test_indicator_shows_a_hand_limited_cap_of_4(driver):
    eight_attack_screen(driver, ["8H", "9H", "10H", "JH"])
    assert "Defended 0 of 4" in driver.log.texts()
