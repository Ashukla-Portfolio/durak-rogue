"""The v14 hand-item catalogue and its hook wiring (E-06, F-35, S-35.1).

Twenty items act inside a match through the engine's hook bus
(durak_engine.hooks): see (knowledge shows), swap, give and draw (meta
operations on the HookContext). Items register per seat, so opponents
can hold them too (S-18.5); with no items attached the bus stays empty
and the standard rules apply unchanged.

Mechanics and rules: durak-rogue.md section 2 (plan v14.1). Timing
follows section 8: Overflow's and Croupier's extra cards come at the end
of the turn, after the refill, so they are extra; Grand Larceny looks
once, at the moment the deck runs out; X-Ray Specs faces the defender
whenever its holder isn't defending.

Random choices use the game's own seeded stream (ctx.rng), so replays
give the same game. Handlers close over their seat and any per-match
state, so a fresh bus per match is all the isolation needed.
"""

from __future__ import annotations

from dataclasses import dataclass

from durak_engine import roles
from durak_engine.hooks import HookBus
from durak_engine.knowledge import lowest_card

RARITY_VALUES = {"Common": 2, "Uncommon": 3, "Rare": 5, "Legendary": 8}
RARITY_POINTS = {"Common": 1, "Uncommon": 2, "Rare": 3, "Legendary": 4}


@dataclass(frozen=True)
class Item:
    """One catalogue entry (T-18.3.1: the catalogue is data)."""

    id: str
    name: str
    rarity: str
    mechanics: tuple[str, ...]  # see / swap / give / draw (section 2)

    @property
    def value(self) -> int:
        """Chips the Deny button pays (section 1)."""
        return RARITY_VALUES[self.rarity]

    @property
    def points(self) -> int:
        """First-estimate strength, used only to size boss parties."""
        return RARITY_POINTS[self.rarity]


CATALOG: dict[str, Item] = {
    item.id: item
    for item in (
        # Common (5)
        Item("peek", "Peek", "Common", ("see",)),
        Item("card_counter", "Card Counter", "Common", ("see",)),
        Item("trump_tell", "Trump Tell", "Common", ("see",)),
        Item("trade_winds", "Trade Winds", "Common", ("swap",)),
        Item("heavy_pockets", "Heavy Pockets", "Common", ("draw",)),
        # Uncommon (5)
        Item("trump_sniffer", "Trump Sniffer", "Uncommon", ("see",)),
        Item("snoop", "Snoop", "Uncommon", ("see",)),
        Item("bait_and_switch", "Bait and Switch", "Uncommon", ("swap",)),
        Item("hand_me_down", "Hand-Me-Down", "Uncommon", ("give",)),
        Item("overflow", "Overflow", "Uncommon", ("draw",)),
        # Rare (5)
        Item("xray_specs", "X-Ray Specs", "Rare", ("see",)),
        Item("switch_hitter", "Switch Hitter", "Rare", ("swap",)),
        Item("last_trade", "Last Trade", "Rare", ("swap",)),
        Item("avalanche", "Avalanche", "Rare", ("draw",)),
        Item("undertow", "Undertow", "Rare", ("draw",)),
        # Legendary (5)
        Item("open_book", "Open Book", "Legendary", ("see",)),
        Item("grand_larceny", "Grand Larceny", "Legendary", ("swap",)),
        Item("puppeteer", "Puppeteer", "Legendary", ("see", "swap")),
        Item("poisoned_well", "Poisoned Well", "Legendary", ("draw",)),
        Item("croupier", "Croupier", "Legendary", ("see", "draw")),
    )
}


def register_items(bus: HookBus, holdings: dict[int, list[str]]) -> None:
    """Register the handlers of every item each seat holds.

    `holdings` maps seat -> item ids. Seats are processed in order and
    each seat's items in the given order, so the registration - and
    therefore the hook order and the seeded stream - is deterministic
    for a given configuration (replays match).
    """
    for seat in sorted(holdings):
        for item_id in holdings[seat]:
            if item_id not in CATALOG:
                raise ValueError(f"unknown item {item_id!r}")
            _REGISTRARS[item_id](bus, seat)


def _opponents(state, holder: int) -> list[int]:
    return [s for s in range(state.n_players) if s != holder]


def _left_of(state, holder: int):
    """The player on the holder's left: the one they attack when they
    lead (section 2) - the next holder clockwise, None when the holder
    is the only one left."""
    return roles.next_holder_after(state, holder)


# -- Common -----------------------------------------------------------------

def _peek(bus, holder):
    """At the start of each match: 1 random card of each opponent's hand."""

    def handler(ctx):
        st = ctx.state
        for o in _opponents(st, holder):
            if st.hands[o]:
                ctx.show(holder, st.hands[o][ctx.rng.randrange(len(st.hands[o]))], o)

    bus.register("match_start", handler)


def _card_counter(bus, holder):
    """Cards an opponent takes from the table are seen in their hand
    until they are played (knowledge sync drops them then)."""

    def handler(ctx, taker, lead_attacker, cards):
        if taker == holder:
            return
        for card in cards:
            ctx.show(holder, card, taker)

    bus.register("take", handler)


def _trump_tell(bus, holder):
    """Whenever an opponent draws a trump from the deck, the holder sees it."""

    def handler(ctx, seat, card):
        if seat != holder and card.is_trump(ctx.state.trump_suit):
            ctx.show(holder, card, seat)

    bus.register("draw", handler)


def _trade_winds(bus, holder):
    """At the start of each match: the holder's lowest card swaps with a
    random card of the player on their left."""

    def handler(ctx):
        left = _left_of(ctx.state, holder)
        if left is not None:
            ctx.swap_lowest_random(holder, left)

    bus.register("match_start", handler)


def _heavy_pockets(bus, holder):
    """The player on the holder's left draws up to 7 cards instead of 6."""

    def handler(ctx, seat):
        return 1 if seat == _left_of(ctx.state, holder) else None

    bus.register("refill_target", handler)


# -- Uncommon ---------------------------------------------------------------

def _trump_sniffer(bus, holder):
    """Every trump in every opponent's hand: shown at the start and kept
    fresh as trumps are drawn."""

    def on_start(ctx):
        st = ctx.state
        for o in _opponents(st, holder):
            for card in st.hands[o]:
                if card.is_trump(st.trump_suit):
                    ctx.show(holder, card, o)

    def on_draw(ctx, seat, card):
        if seat != holder and card.is_trump(ctx.state.trump_suit):
            ctx.show(holder, card, seat)

    bus.register("match_start", on_start)
    bus.register("draw", on_draw)


def _snoop(bus, holder):
    """At the start of each match: the 2 highest cards of each opponent
    (trumps above plain, then by rank - the lowest_card order reversed)."""

    def handler(ctx):
        st = ctx.state
        for o in _opponents(st, holder):
            top = sorted(
                st.hands[o],
                key=lambda c: (c.is_trump(st.trump_suit), c.plain_sort_key),
                reverse=True,
            )[:2]
            for card in top:
                ctx.show(holder, card, o)

    bus.register("match_start", handler)


def _bait_and_switch(bus, holder):
    """When the holder takes, one random card they took swaps for a
    random card of the player who led the attack."""

    def handler(ctx, taker, lead_attacker, cards):
        if taker != holder:
            return
        st = ctx.state
        theirs = st.hands[lead_attacker]
        taken = [c for c in cards if c in st.hands[taker]]
        if not theirs or not taken:
            return
        a = taken[ctx.rng.randrange(len(taken))]
        b = theirs[ctx.rng.randrange(len(theirs))]
        ctx.swap(a, taker, b, lead_attacker)

    bus.register("take", handler)


def _hand_me_down(bus, holder):
    """When a defender takes an attack the holder led, the holder's
    lowest card goes into their hand with it."""

    def handler(ctx, taker, lead_attacker, cards):
        if lead_attacker != holder or taker == holder:
            return
        low = lowest_card(ctx.state, holder)
        if low is not None:
            ctx.give(holder, taker, low)

    bus.register("take", handler)


def _overflow(bus, holder):
    """When a defender beats every card of an attack the holder led, they
    draw 1 extra card - at the end of the turn, after the refill, so it
    is extra (section 8)."""

    def handler(ctx, success, lead_attacker, defender, deck_empty):
        if success and lead_attacker == holder:
            ctx.extra_draw(defender, 1)

    bus.register("turn_end", handler)


# -- Rare -------------------------------------------------------------------

def _xray_specs(bus, holder):
    """The holder sees the hand of whoever they face: the defender when
    they attack, the lead attacker when they defend - and the defender
    whenever the holder isn't defending (section 8)."""

    def handler(ctx, turn_number, attacker, defender):
        st = ctx.state
        target = attacker if defender == holder else defender
        for card in list(st.hands[target]):
            ctx.show(holder, card, target)

    bus.register("turn_start", handler)


def _switch_hitter(bus, holder):
    """At the start of each turn the holder defends, their lowest card
    swaps for a random card of the lead attacker."""

    def handler(ctx, turn_number, attacker, defender):
        if defender == holder:
            ctx.swap_lowest_random(holder, attacker)

    bus.register("turn_start", handler)


def _last_trade(bus, holder):
    """Once the deck is empty, at the end of each turn the holder's
    lowest card swaps for a random card of the opponent holding the
    fewest cards (ties by seat index)."""

    def handler(ctx, success, lead_attacker, defender, deck_empty):
        if not deck_empty:
            return
        st = ctx.state
        others = [s for s in _opponents(st, holder) if st.hands[s]]
        if not others:
            return
        fewest = min(others, key=lambda s: (len(st.hands[s]), s))
        ctx.swap_lowest_random(holder, fewest)

    bus.register("turn_end", handler)


def _avalanche(bus, holder):
    """Every opponent draws up to 7 cards instead of 6."""

    def handler(ctx, seat):
        return 1 if seat != holder else None

    bus.register("refill_target", handler)


def _undertow(bus, holder):
    """When a defender takes an attack the holder led, they also draw 2
    cards from the deck at once."""

    def handler(ctx, taker, lead_attacker, cards):
        if lead_attacker == holder and taker != holder:
            ctx.extra_draw(taker, 2)

    bus.register("take", handler)


# -- Legendary ----------------------------------------------------------------

def _open_book(bus, holder):
    """Every opponent's hand is open to the holder."""

    def handler(ctx):
        st = ctx.state
        for o in _opponents(st, holder):
            ctx.show_hand(holder, o)

    bus.register("match_start", handler)


def _grand_larceny(bus, holder):
    """Once per match, when the deck runs out, the holder swaps hands
    with the opponent holding the fewest cards, if they hold fewer than
    the holder (section 8: the look happens once, at that moment)."""

    def handler(ctx):
        st = ctx.state
        others = [s for s in _opponents(st, holder) if st.hands[s]]
        if not others:
            return
        fewest = min(others, key=lambda s: (len(st.hands[s]), s))
        if len(st.hands[fewest]) < len(st.hands[holder]):
            ctx.swap_hands(holder, fewest)

    bus.register("deck_empty", handler)


def _puppeteer(bus, holder):
    """The holder sees the hand of the player on their left, and at the
    start of every turn their lowest card swaps for a random card of
    theirs."""

    def handler(ctx, turn_number, attacker, defender):
        st = ctx.state
        left = _left_of(st, holder)
        if left is None:
            return
        for card in list(st.hands[left]):
            ctx.show(holder, card, left)
        ctx.swap_lowest_random(holder, left)

    bus.register("turn_start", handler)


def _poisoned_well(bus, holder):
    """Every opponent draws up to 8 cards instead of 6."""

    def handler(ctx, seat):
        return 2 if seat != holder else None

    bus.register("refill_target", handler)


def _croupier(bus, holder):
    """The holder sees every card an opponent draws from the deck, and
    whenever an opponent beats a card the holder played, they draw 1
    extra card - at the end of the turn, after the refill, so it is
    extra (section 8)."""
    pending: dict[int, int] = {}

    def on_draw(ctx, seat, card):
        if seat != holder:
            ctx.show(holder, card, seat)

    def on_beaten(ctx, seat, card, attack_card, attack_seat):
        if attack_seat == holder and seat != holder:
            pending[seat] = pending.get(seat, 0) + 1

    def on_turn_end(ctx, success, lead_attacker, defender, deck_empty):
        for s, count in sorted(pending.items()):
            ctx.extra_draw(s, count)
        pending.clear()

    bus.register("draw", on_draw)
    bus.register("card_beaten", on_beaten)
    bus.register("turn_end", on_turn_end)


_REGISTRARS = {
    "peek": _peek,
    "card_counter": _card_counter,
    "trump_tell": _trump_tell,
    "trade_winds": _trade_winds,
    "heavy_pockets": _heavy_pockets,
    "trump_sniffer": _trump_sniffer,
    "snoop": _snoop,
    "bait_and_switch": _bait_and_switch,
    "hand_me_down": _hand_me_down,
    "overflow": _overflow,
    "xray_specs": _xray_specs,
    "switch_hitter": _switch_hitter,
    "last_trade": _last_trade,
    "avalanche": _avalanche,
    "undertow": _undertow,
    "open_book": _open_book,
    "grand_larceny": _grand_larceny,
    "puppeteer": _puppeteer,
    "poisoned_well": _poisoned_well,
    "croupier": _croupier,
}