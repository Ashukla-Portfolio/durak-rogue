"""Screen layout as plain arithmetic (T-12.2.1, S-12.2).

Everything is computed from the window size, so a resized window just gets a
new layout. Rectangles are (x, y, w, h) tuples; no pygame needed, which keeps
the overlap checks simple to test.

The screen is split into horizontal bands that cannot collide:

    top bar      trump indicator (left) and whose move it is (centre)
    seat row     the other players, left to right in clockwise order from the
                 viewer (so the next seat clockwise is on the left)
    middle       deck + face-up trump card (left), "defended x of cap", table
    message      feedback such as why a click was not allowed
    hand         the viewing player's cards
    buttons      Take / Pass / Reveal (only those that are legal)
"""

import math

from durak_ui.cards_art import CARD_RATIO, corner_size

ROW_OVERLAP = 0.42     # a lower hand row starts this far (x card height) below the row above
# Pairs the table is sized for, so adding one never moves the ones already
# there. Six rather than more because sizing for eight or more shrinks the
# table cards at the minimum window (45 px instead of 63), and a turn rarely
# runs past six. Beyond this the grid grows and the cards may step down.
PAIR_CAPACITY = 6


def overlaps(a, b) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def card_size(width: int, height: int) -> tuple[int, int]:
    """Card size for the hand and table, scaled with the window."""
    w = max(44, min(96, int(height * 0.105)))
    return w, int(w * CARD_RATIO)


class Layout:
    def __init__(self, width: int, height: int, players: int, viewer: int):
        self.width, self.height = width, height
        self.players, self.viewer = players, viewer
        self.card_w, self.card_h = cw, ch = card_size(width, height)

        # Top bar
        self.indicator = (10, 6, 200, 28)
        self.status = (220, 6, width - 440, 28)
        self.info = (width - 214, 6, 204, 28)                               # run progress
        # Seat row
        self.seat_row = (10, 42, width - 20, 72)
        self.seats = self._seat_regions()
        # Bottom: buttons, hand (room for two overlapping rows), message line
        self.buttons_area = (int(width * 0.10), height - 44, int(width * 0.80), 36)
        hand_h = int(ch * (1 + ROW_OVERLAP)) + 16
        self.hand_area = (int(width * 0.10), self.buttons_area[1] - hand_h - 4, int(width * 0.80), hand_h)
        self.message = (int(width * 0.10), self.hand_area[1] - 30, int(width * 0.80), 26)
        # Middle: deck and trump card on the left, the table on the right
        top = self.seat_row[1] + self.seat_row[3] + 10
        bottom = self.message[1] - 6
        self.deck = (16, top + 24, cw, ch)
        self.trump_card = (16 + int(cw * 0.55), top + 24 + int(ch * 0.3), cw, ch)
        table_x = 16 + int(cw * 1.55) + 30
        self.cap_indicator = (table_x, top, width - table_x - 16, 24)
        self.table = (table_x, top + 28, width - table_x - 16, bottom - top - 28)

    # --- seats ---------------------------------------------------------------
    def seat_order(self) -> list[int]:
        """Other seats, clockwise from the viewer: shown left to right."""
        return [(self.viewer + k) % self.players for k in range(1, self.players)]

    def _seat_regions(self) -> dict:
        x0, y0, row_w, row_h = self.seat_row
        others = self.seat_order()
        gap = 8
        w = min(220, (row_w - gap * (len(others) - 1)) / len(others))
        span = w * len(others) + gap * (len(others) - 1)
        left = x0 + (row_w - span) / 2
        return {seat: (int(left + i * (w + gap)), y0, int(w), row_h) for i, seat in enumerate(others)}

    def fixed_areas(self) -> dict:
        areas = {"indicator": self.indicator, "status": self.status, "info": self.info, "hand": self.hand_area,
                 "buttons": self.buttons_area, "message": self.message, "table": self.table,
                 "cap": self.cap_indicator, "deck": self.deck, "trump_card": self.trump_card}
        areas.update({f"seat{s}": r for s, r in self.seats.items()})
        return areas

    # --- hand ----------------------------------------------------------------
    def hand_rects(self, count: int) -> list:
        """Rects for `count` hand cards, left to right. Cards overlap when needed but
        each card's rank/suit corner stays visible; more rows (and smaller cards)
        are used when one row would hide corners."""
        if count == 0:
            return []
        x0, y0, area_w, area_h = self.hand_area
        for scale in (1.0, 0.85, 0.72, 0.6, 0.5, 0.42):
            cw, ch = int(self.card_w * scale), int(self.card_h * scale)
            corner_w, _ = corner_size(cw, ch)
            per_row = max(1, int((area_w - cw) // corner_w) + 1)
            rows = math.ceil(count / per_row)
            if ch * (1 + ROW_OVERLAP * (rows - 1)) <= area_h - 8:
                break
        rects = []
        for row in range(rows):
            in_row = min(per_row, count - row * per_row)
            step = cw + 6 if in_row < 2 else min(cw + 6, (area_w - cw) / (in_row - 1))
            span = cw + step * (in_row - 1)
            left = x0 + (area_w - span) / 2
            top = y0 + 4 + row * int(ch * ROW_OVERLAP)
            rects += [(int(left + i * step), int(top), cw, ch) for i in range(in_row)]
        return rects

    # --- table -----------------------------------------------------------------
    def _defender_anchor(self, defender) -> tuple[float, float]:
        """The point pairs are laid out from: the defender's seat, or the
        bottom of the table when the defender is the viewer (S-12.12)."""
        if defender is not None and defender in self.seats:
            sx, sy, sw, sh = self.seats[defender]
            return sx + sw / 2, sy + sh / 2
        tx, ty, tw, th = self.table
        return tx + tw / 2, ty + th

    def pair_rects(self, count: int, defender=None) -> list:
        """(attack rect, defence rect) per pair, laid out from the defender's
        side (S-12.12, T-12.12.1).

        The first pair sits nearest the defender's seat and the cells are fixed
        for the turn, so adding a pair never moves the ones already there. The
        defence card is offset down-right so the attack card's corner stays
        readable.
        """
        if count == 0:
            return []
        tx, ty, tw, th = self.table
        capacity = max(count, PAIR_CAPACITY)
        for scale in (1.0, 0.85, 0.72, 0.6, 0.5, 0.42, 0.36, 0.3):
            w, h = int(self.card_w * scale), int(self.card_h * scale)
            dx, dy = corner_size(w, h)
            dx, dy = dx + 2, dy + 2
            cell_w, cell_h = w + dx + 8, h + dy + 8
            cols = max(1, int(tw // cell_w))
            rows = math.ceil(capacity / cols)
            if rows * cell_h <= th:
                break
        left = tx + (tw - cols * cell_w) / 2
        # Order the cells by distance from the defender, nearest first. The key
        # is the position the card is actually drawn at - the integer rect, not
        # the float cell centre - so the ordering matches what the player sees
        # even where two cells are nearly equidistant.
        ax, ay = self._defender_anchor(defender)
        cells = []
        for i in range(rows * cols):
            row, col = divmod(i, cols)
            x, y = int(left + col * cell_w), int(ty + 4 + row * cell_h)
            cells.append(((x + w / 2 - ax) ** 2 + (y + h / 2 - ay) ** 2, row, col, x, y))
        cells.sort()
        rects = []
        for i in range(count):
            _d, row, col, x, y = cells[i]
            rects.append(((x, y, w, h), (x + dx, y + dy, w, h)))
        return rects

    # --- buttons ------------------------------------------------------------------
    def button_rects(self, names: list[str]) -> dict:
        x0, y0, area_w, area_h = self.buttons_area
        gap = 12
        w = 130
        span = len(names) * w + max(0, len(names) - 1) * gap
        if span > area_w and names:
            # Narrower rather than running off the window at a small size.
            w = max(60, int((area_w - gap * (len(names) - 1)) / len(names)))
            span = len(names) * w + max(0, len(names) - 1) * gap
        left = x0 + (area_w - span) / 2
        return {name: (int(left + i * (w + gap)), y0, w, area_h) for i, name in enumerate(names)}