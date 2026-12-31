"""Layout arithmetic (T-12.2.1, S-12.2): every region stays inside the
window, seat boxes never overlap for 2-8 players, hand and table cards keep
their rank/suit corners visible however many there are, and the buttons fit
and separate. Pure arithmetic - durak_ui.layout needs no pygame and no
display, so these checks run anywhere."""

from durak_ui.cards_art import corner_size
from durak_ui.layout import Layout, card_size, overlaps

SIZES = [(800, 600), (1280, 720), (1920, 1080)]


def test_card_size_clamps():
    for width, height in SIZES:
        w, h = card_size(width, height)
        assert 44 <= w <= 96
        assert h > w


def test_fixed_areas_inside_window():
    for width, height in SIZES:
        lay = Layout(width, height, 4, 0)
        for name, rect in lay.fixed_areas().items():
            x, y, w, h = rect
            assert x >= 0 and y >= 0, f"{name} negative at {width}x{height}"
            assert w > 0 and h > 0, f"{name} empty at {width}x{height}"
            assert x + w <= width + 1, f"{name} exceeds width at {width}x{height}"
            assert y + h <= height + 1, f"{name} exceeds height at {width}x{height}"


def test_seat_order_clockwise_from_viewer():
    assert Layout(1280, 720, 5, 2).seat_order() == [3, 4, 0, 1]
    assert Layout(1280, 720, 8, 0).seat_order() == [1, 2, 3, 4, 5, 6, 7]


def test_seat_regions_do_not_overlap_for_2_to_8_players():
    for width, height in SIZES:
        for players in range(2, 9):
            lay = Layout(width, height, players, 0)
            regions = list(lay.seats.values())
            assert len(regions) == players - 1
            for i, a in enumerate(regions):
                for b in regions[i + 1:]:
                    assert not overlaps(a, b), f"{players}p at {width}x{height}"


def test_hand_cards_keep_their_corners_visible():
    for width, height in SIZES:
        lay = Layout(width, height, 4, 0)
        x0, y0, area_w, area_h = lay.hand_area
        for count in (1, 6, 12, 20, 33):
            rects = lay.hand_rects(count)
            assert len(rects) == count
            for x, y, w, h in rects:
                assert x >= x0 - 1 and x + w <= x0 + area_w + 1, f"{count} cards at {width}x{height}"
                assert y >= y0 - 1 and y + h <= y0 + area_h + 8, f"{count} cards at {width}x{height}"
            # No later card may cover an earlier card's rank/suit corner (1 px
            # of slack absorbs the int() rounding of the positions).
            for i, (x, y, w, h) in enumerate(rects):
                cw, ch = corner_size(w, h)
                cx, cy, cwid, chgt = x + 1, y + 1, cw - 2, ch - 2
                for j in range(i + 1, len(rects)):
                    x2, y2, w2, h2 = rects[j]
                    covers = x2 <= cx + cwid and x2 + w2 > cx and y2 <= cy + chgt and y2 + h2 > cy
                    assert not covers, f"card {j} covers card {i}'s corner ({count} cards)"


def test_empty_counts():
    lay = Layout(1280, 720, 4, 0)
    assert lay.hand_rects(0) == []
    assert lay.pair_rects(0) == []


def test_pair_rects_fit_the_table_and_offset_the_defence():
    for width, height in SIZES:
        lay = Layout(width, height, 4, 0)
        tx, ty, tw, th = lay.table
        for count in (1, 4, 8, 12):
            pairs = lay.pair_rects(count)
            assert len(pairs) == count
            for a_rect, d_rect in pairs:
                ax, ay, aw, ah = a_rect
                assert ax >= tx - 1 and ax + aw <= tx + tw + 1, f"{count} pairs at {width}x{height}"
                assert ay >= ty - 1 and ay + ah <= ty + th + 8, f"{count} pairs at {width}x{height}"
                assert d_rect[0] > ax and d_rect[1] > ay, "defence must sit down-right"
            for i in range(count):
                for j in range(i + 1, count):
                    assert not overlaps(pairs[i][0], pairs[j][0]), f"{count} pairs overlap"


def test_button_rects_fit_and_separate():
    lay = Layout(1280, 720, 4, 0)
    rects = lay.button_rects(["take", "pass", "reveal"])
    assert set(rects) == {"take", "pass", "reveal"}
    values = list(rects.values())
    for i, a in enumerate(values):
        for b in values[i + 1:]:
            assert not overlaps(a, b)
    x0, _y0, area_w, _ah = lay.buttons_area
    for rect in values:
        assert rect[0] >= x0 - 1 and rect[0] + rect[2] <= x0 + area_w + 1

def test_button_rects_narrow_rather_than_run_off_the_window():
    # Six buttons at the minimum window size: narrower buttons, still inside
    # the button band and still clear of each other.
    lay = Layout(800, 600, 4, 0)
    names = ["take", "pass", "reveal", "undo", "pause", "moves"]
    rects = lay.button_rects(names)
    assert set(rects) == set(names)
    x0, _y0, area_w, _ah = lay.buttons_area
    for rect in rects.values():
        assert rect[0] >= x0 - 1 and rect[0] + rect[2] <= x0 + area_w + 1
        assert rect[2] >= 60
    values = list(rects.values())
    for i, a in enumerate(values):
        for b in values[i + 1:]:
            assert not overlaps(a, b)


def test_first_pair_sits_nearest_the_defenders_seat():
    """S-12.12 / T-12.12.1: the first pair lies nearest the defender's seat,
    at every seat count and window size."""
    for width, height in SIZES:
        for players in range(2, 9):
            lay = Layout(width, height, players, 0)
            for defender in range(players):
                pairs = lay.pair_rects(4, defender)
                ax, ay = lay._defender_anchor(defender)

                def dist(rect):
                    return (rect[0] + rect[2] / 2 - ax) ** 2 + (rect[1] + rect[3] / 2 - ay) ** 2

                assert dist(pairs[0][0]) == min(dist(r[0]) for r in pairs), \
                    f"{width}x{height} with {players} players, defender {defender}"


def test_adding_a_pair_never_moves_the_ones_already_there():
    """S-12.12: the cells are fixed for the turn, so a new attack appears in a
    free cell instead of rearranging the table.

    Guaranteed up to PAIR_CAPACITY, which is what a turn normally reaches.
    Beyond that the grid grows and the cards may step down, so the test stops
    at the capacity rather than promising more than the layout gives.
    """
    from durak_ui.layout import PAIR_CAPACITY
    for width, height in SIZES:
        for players in range(2, 9):
            lay = Layout(width, height, players, 0)
            for defender in range(players):
                one = lay.pair_rects(1, defender)[0][0]
                for count in range(2, PAIR_CAPACITY + 1):
                    assert lay.pair_rects(count, defender)[0][0] == one, \
                        f"{width}x{height} with {players} players: the first pair moved"


def test_table_cards_keep_their_size_up_to_the_capacity():
    """The capacity is six rather than more because sizing for eight or more
    shrinks the table cards at the minimum window; this keeps that honest."""
    lay = Layout(800, 600, 4, 0)
    for count in range(1, 7):
        assert lay.pair_rects(count, 1)[0][0][2] == lay.card_w, \
            f"{count} pairs already shrank the table cards"
