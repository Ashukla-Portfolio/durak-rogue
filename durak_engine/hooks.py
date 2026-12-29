"""Engine hook points with standard-rule defaults (S-18.2, T-18.2.1).

The engine fires named hook points at well-defined moments (setup, cap,
beat, pile-on, transfer, take, draw, turn end - T-18.2.2 - plus the v14
hand hooks of T-31.2.1). With no bus attached, or no handler registered,
the standard rules apply unchanged: "0 regressions without items"
(S-18.2). Every hook fires once per occurrence.

Handlers receive a HookContext (the game plus the deterministic meta
operations: show, swap, give, extra draws) and keyword arguments
describing the occurrence. A handler may return a value; the engine
collects the list (used by the rank and refill hooks).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

# Every hook point in the engine, in the order they can occur.
HOOK_POINTS = (
    "match_start",  # after the deal, before the first lead
    "turn_start",  # each new turn, before the lead decision
    "ranks_base",  # when a turn's ranks-in-play set is opened
    "opening_extra",  # when the opening-attack legality is computed
    "lead",  # after the opening attack lands on the table
    "pile_on",  # after each pile-on card lands
    "cap_set",  # whenever the defence cap is (re)computed
    "card_beaten",  # after a defence card beats an attack card
    "transfer",  # after the attack is passed on
    "take",  # after the defender takes the table
    "turn_success",  # after a turn is resolved as beaten off
    "hand_changed",  # after any seat's hand gained or lost cards
    "draw",  # after a card is drawn from the deck into a hand
    "deck_empty",  # the moment the deck runs out
    "turn_end",  # after the refill, before the roles rotate
    "refill_own",  # while computing a seat's own refill adjustment
    "refill_target",  # while computing what another seat's items raise
)

Handler = Callable[..., Any]


@dataclass
class HookContext:
    """Handed to every handler: the game plus deterministic meta ops."""

    game: Any  # durak_engine.game.Game (Any avoids the import cycle)
    fired: list[str] = field(default_factory=list)

    @property
    def state(self):
        return self.game.state

    @property
    def rng(self):
        return self.game.rng

    # -- meta operations (all logged, all replay-exact) ------------------
    def show(self, knower: int, card, owner: int) -> bool:
        from . import knowledge

        ok = knowledge.show(self.state, knower, card, owner)
        if ok:
            self.game._log("show", knower=knower, card=str(card), owner=owner)
        return ok

    def show_hand(self, knower: int, owner: int) -> None:
        from . import knowledge

        for card in list(self.state.hands[owner]):
            self.show(knower, card, owner)

    def swap(self, card_a, seat_a: int, card_b, seat_b: int) -> None:
        """Swap two cards between two hands (game stream untouched)."""
        ha, hb = self.state.hands[seat_a], self.state.hands[seat_b]
        ia = ha.index(card_a)
        ib = hb.index(card_b)
        ha[ia], hb[ib] = card_b, card_a
        self.game._log("swap", seat_a=seat_a, card_a=str(card_a), seat_b=seat_b, card_b=str(card_b))

    def swap_lowest_random(self, seat: int, other: int) -> None:
        """Swap the seat's lowest card for a random card of `other`."""
        from . import knowledge

        low = knowledge.lowest_card(self.state, seat)
        hand = self.state.hands[other]
        if low is None or not hand or seat == other:
            return
        pick = hand[self.rng.randrange(len(hand))]
        self.swap(low, seat, pick, other)

    def give(self, frm: int, to: int, card) -> None:
        """Move one of the holder's cards into another hand."""
        self.state.hands[frm].remove(card)
        self.state.hands[to].append(card)
        self.game._log("give", frm=frm, to=to, card=str(card))

    def swap_hands(self, seat_a: int, seat_b: int) -> None:
        """Exchange two seats' whole hands (Grand Larceny)."""
        ha, hb = self.state.hands[seat_a], self.state.hands[seat_b]
        ha[:], hb[:] = hb[:], ha[:]
        self.game._log("swap_hands", seat_a=seat_a, seat_b=seat_b)

    def extra_draw(self, seat: int, count: int) -> None:
        """Draw `count` cards from the deck into a hand (fires draw hooks
        through the game so see-items still see them)."""
        self.game._draw_into(seat, count, hook=True)


class HookBus:
    """Registry of handlers per hook point, with stable priorities."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[tuple[int, int, Handler]]] = {p: [] for p in HOOK_POINTS}
        self._counter = 0

    def register(self, point: str, handler: Handler, priority: int = 0) -> None:
        if point not in self._handlers:
            raise ValueError(f"unknown hook point {point!r}")
        self._counter += 1
        self._handlers[point].append((priority, self._counter, handler))
        self._handlers[point].sort(key=lambda t: (t[0], t[1]))

    def handlers_for(self, point: str) -> list[Handler]:
        return [h for _p, _c, h in self._handlers[point]]

    def fire(self, point: str, ctx: HookContext, **kw) -> list[Any]:
        ctx.fired.append(point)
        return [h(ctx, **kw) for h in self.handlers_for(point)]

    def is_empty(self) -> bool:
        return not any(self._handlers.values())