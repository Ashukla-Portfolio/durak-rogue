"""The match: setup, the turn machine and action application (E-02 core).

Phases (S-04.4, S-05.6, F-06, F-07):

    lead      the lead attacker plays the opening attack (T-05.1.1)
    offer     pile-on offers go clockwise from the attacker (T-05.6.1);
              a new round opens after each defence card (T-05.6.2) and
              closes into the defence phase (T-05.6.3)
    defend    the defender beats, takes (T-06.5.1) or passes the attack on
              (F-07); the cap gates how many attacks may be defended
              (T-04.3.1, T-06.4.2); at the cap the turn succeeds and the
              undefended excess returns to its owners (T-06.6.2, T-06.7.1)
    over      the deck is empty and at most one player holds cards
              (T-04.5.1); the finish order is the out order plus the durak

The game's own seeded stream (self.rng) feeds every random choice inside
the engine - deck shuffle, first-player redraws, item effects - so a
replay of the same seed and actions gives the same game (S-08.2).
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from . import defence, knowledge, roles
from .actions import (
    Action,
    Add,
    Defend,
    Lead,
    PassOffer,
    RevealTransfer,
    Take,
    Transfer,
    TrumpTransfer,
)
from .cards import Card
from .deck import build_deck, deck_size
from .hooks import HookBus, HookContext
from .state import AttackCard, GameState, Pair, check_conservation

HAND_SIZE = 6
TIE_ROUNDS = 10  # termination of repeated first-player ties (T-03.5.2)


@dataclass(frozen=True)
class Outcome:
    """What the match decided (T-19.2.1): the finishing order, the places
    and the victory.

    The winner is the first seat out (S-19.2: a victory is going out
    first); the durak is the last to hold cards. Places are 1-based.
    """

    finishing_order: tuple[int, ...]
    winner: int | None
    durak: int | None

    def place(self, seat: int) -> int | None:
        """1-based place of a seat, or None if it never finished."""
        try:
            return self.finishing_order.index(seat) + 1
        except ValueError:
            return None


class Game:
    def __init__(self, seed: int, n_players: int, bus: HookBus | None = None) -> None:
        if not 2 <= n_players <= 8:
            raise ValueError(f"n_players must be 2..8, got {n_players}")
        self.seed = seed
        self.n_players = n_players
        self.rng = random.Random(seed)
        self.bus = bus
        self.events: list[dict] = []
        self.applied_actions: list[Action] = []  # replay input (T-08.2.2)
        self._pending: dict[int, list[Card]] = {}
        st = GameState(
            seed=seed,
            n_players=n_players,
            total_cards=deck_size(n_players),
            hands=[[] for _ in range(n_players)],
            beaten=[0] * n_players,
            taken=[0] * n_players,
        )
        self.state = st
        knowledge.init_knowledge(st)
        self._ctx = HookContext(game=self)
        self._setup()

    @property
    def outcome(self) -> Outcome:
        """Finishing order, places and victory (T-19.2.1) - only once the
        match is over (S-04.5)."""
        st = self.state
        if not st.finished:
            raise ValueError("the game is not over yet")
        order = tuple(st.finishing_order)
        return Outcome(
            finishing_order=order,
            winner=order[0] if order else None,
            durak=st.durak,
        )

    # -- setup -----------------------------------------------------------
    def _setup(self) -> None:
        st = self.state
        deck = build_deck(st.n_players)
        self.rng.shuffle(deck)
        st.deck = deck
        # Trump designation (S-03.3, T-03.3.1): flip the top card, move it
        # to the bottom; its suit is trump.
        trump = deck.pop(0)
        deck.append(trump)
        st.trump_suit = trump.suit
        st.trump_card = trump
        self._log("trump", card=str(trump))
        # First-player draw (S-03.4, T-03.4.1) before the deal.
        drawn: list[tuple[int, Card]] = []
        for seat in range(st.n_players):
            if not deck:
                break
            card = deck.pop(0)
            drawn.append((seat, card))
            if card is st.trump_card:
                st.trump_card = None
        first = self._first_player(drawn)
        # Reshuffle the drawn cards back into the deck, then deal.
        back = [card for _seat, card in drawn]
        self.rng.shuffle(back)
        st.deck = back + deck
        # Round-robin dealer (T-03.2.1).
        for _round in range(HAND_SIZE):
            for seat in range(st.n_players):
                st.hands[seat].append(st.deck.pop(0))
        st.attacker = st.lead_attacker = first
        nxt = roles.next_holder_after(st, first)
        assert nxt is not None
        st.defender = nxt
        st.phase = "lead"
        self._log("deal", first=first, trump=str(trump))
        self._fire("match_start")
        self._fire(
            "turn_start", turn_number=1, attacker=st.attacker, defender=st.defender
        )
        self._fire_hand_changed()
        knowledge.sync_knowledge(st)
        check_conservation(st)

    def _first_player(self, drawn: list[tuple[int, Card]]) -> int:
        """Highest trump of the first-player draw wins (T-03.4.1); ties
        re-draw among the tied players (T-03.5.1) and repeated ties
        terminate at the lowest seat index (T-03.5.2)."""
        st = self.state

        def winners(cards: list[tuple[int, Card]]) -> list[int] | None:
            trumps = [(seat, c) for seat, c in cards if c.is_trump(st.trump_suit)]
            if not trumps:
                return None
            best = max(c.rank for _s, c in trumps)
            return sorted(seat for seat, c in trumps if c.rank == best)

        tied = winners(drawn)
        rounds = 0
        while tied is None or len(tied) > 1:
            if rounds >= TIE_ROUNDS or not st.deck:
                break
            rounds += 1
            seats = list(range(st.n_players)) if tied is None else tied
            redraw: list[tuple[int, Card]] = []
            for seat in seats:
                if not st.deck:
                    break
                card = st.deck.pop(0)
                redraw.append((seat, card))
                if card is st.trump_card:
                    st.trump_card = None
            drawn.extend(redraw)
            new_tied = winners(redraw)
            if new_tied is not None:
                tied = new_tied
        if tied is None or len(tied) > 1:
            tied = tied if tied is not None else list(range(st.n_players))
            return min(tied)
        return tied[0]

    # -- hook plumbing ---------------------------------------------------
    def _fire(self, point: str, **kw):
        if self.bus is not None:
            return self.bus.fire(point, self._ctx, **kw)
        return []

    def _log(self, kind: str, **kw) -> None:
        self.events.append({"seq": len(self.events), "type": kind, **kw})

    def _note_hand_change(self, seat: int, card: Card) -> None:
        self._pending.setdefault(seat, []).append(card)

    def _fire_hand_changed(self) -> None:
        for seat, cards in self._pending.items():
            self._fire("hand_changed", seat=seat, entered=cards)
        self._pending = {}

    def _draw_into(self, seat: int, count: int, hook: bool = False) -> int:
        """Draw up to `count` cards from the deck into a hand (T-04.4.2)."""
        st = self.state
        drawn = 0
        for _ in range(count):
            if not st.deck:
                break
            card = st.deck.pop(0)
            st.hands[seat].append(card)
            drawn += 1
            self._log("draw", seat=seat, card=str(card))
            if card is st.trump_card:
                st.trump_card = None
                self._log("trump_card_in_hand", seat=seat, card=str(card))
            if hook:
                self._fire("draw", seat=seat, card=card)
            self._note_hand_change(seat, card)
        return drawn

    def widened_openings(self, seat: int) -> set[Card]:
        """Extra opening cards item hooks allow (S-05.7, T-05.7.1)."""
        extra: set[Card] = set()
        for result in self._fire("opening_extra", seat=seat):
            if result:
                extra |= set(result)
        return extra

    def base_ranks(self) -> set[int]:
        """Ranks always in play this turn, per item hooks (v9 rank-adding
        items: Small Change, Penny Ante, Loose Rules and friends)."""
        ranks: set[int] = set()
        for result in self._fire("ranks_base", lead_attacker=self.state.lead_attacker):
            if result:
                ranks |= set(result)
        return ranks

    def refill_target(self, seat: int) -> int:
        """A seat's refill target: 6, plus its own items' change, plus the
        largest raise any other seat's items give it (plan v14.1, section 8)."""
        own = sum(r for r in self._fire("refill_own", seat=seat) if isinstance(r, int))
        raises = [r for r in self._fire("refill_target", seat=seat) if isinstance(r, int)]
        return max(1, HAND_SIZE + own + (max(raises) if raises else 0))

    # -- legal actions ---------------------------------------------------
    def legal_actions(self) -> list[Action]:
        from .api import legal_actions

        return legal_actions(self)

    def decision_seat(self) -> int | None:
        st = self.state
        if st.phase == "lead":
            return st.attacker
        if st.phase == "offer":
            return st.offer_queue[st.offer_pos] if st.offer_pos < len(st.offer_queue) else None
        if st.phase == "defend":
            return st.defender
        return None

    # -- applying actions -------------------------------------------------
    def apply(self, action: Action) -> None:
        st = self.state
        if st.phase == "over":
            raise ValueError("the game is over")
        legal = self.legal_actions()
        if action not in legal:
            raise ValueError(f"illegal action: {action!r}")
        self._pending = {}
        if isinstance(action, Lead):
            self._on_lead(action)
        elif isinstance(action, Add):
            self._on_add(action)
        elif isinstance(action, PassOffer):
            self._on_pass()
        elif isinstance(action, Defend):
            self._on_defend(action)
        elif isinstance(action, Take):
            self._on_take()
        elif isinstance(action, Transfer):
            self._on_transfer(action.card, action.to, "discard")
        elif isinstance(action, TrumpTransfer):
            self._on_transfer(action.card, action.to, "discard_trump")
        elif isinstance(action, RevealTransfer):
            self._on_transfer(action.card, action.to, "reveal")
        else:  # pragma: no cover
            raise TypeError(f"unknown action {action!r}")
        self.applied_actions.append(action)
        self._fire_hand_changed()
        knowledge.sync_knowledge(st)
        check_conservation(st)

    def _on_lead(self, action: Lead) -> None:
        st = self.state
        seat = st.attacker
        card = action.card
        st.hands[seat].remove(card)
        st.pairs = [Pair(AttackCard(card, seat))]
        st.attack_order = [(seat, card)]
        st.ranks_in_play = set(self.base_ranks()) | {int(card.rank)}
        self._log("lead", seat=seat, card=str(card))
        self._fire("lead", seat=seat, card=card)
        self._open_offer_round()

    def _open_offer_round(self) -> None:
        st = self.state
        st.phase = "offer"
        st.offer_queue = roles.eligible_throwins(st)
        st.offer_pos = 0
        self._log("offer_round", queue=list(st.offer_queue))

    def _on_add(self, action: Add) -> None:
        st = self.state
        seat = st.offer_queue[st.offer_pos]
        card = action.card
        st.hands[seat].remove(card)
        st.pairs.append(Pair(AttackCard(card, seat)))
        st.attack_order.append((seat, card))
        st.ranks_in_play.add(int(card.rank))
        self._log("add", seat=seat, card=str(card))
        self._fire("pile_on", seat=seat, card=card)
        self._advance_offer()

    def _on_pass(self) -> None:
        st = self.state
        self._log("pass_offer", seat=st.offer_queue[st.offer_pos])
        self._advance_offer()

    def _advance_offer(self) -> None:
        st = self.state
        st.offer_pos += 1
        if st.offer_pos >= len(st.offer_queue):
            self._enter_defend()

    def _enter_defend(self) -> None:
        st = self.state
        st.phase = "defend"
        # The cap is the defender's hand size when the defence phase opens
        # (T-04.3.1); it is recomputed after a transfer (T-07.4.1) but NOT
        # on re-entries after defence cards - shrinking it with every
        # defence would trigger success at half the hand and feed excess
        # cards back to the attackers.
        if st.defended_count == 0:
            self._refresh_cap()

    def _refresh_cap(self) -> None:
        st = self.state
        cap = roles.compute_cap(st)
        results = self._fire("cap_set", seat=st.defender, cap=cap)
        caps = [r for r in results if isinstance(r, int)]
        if caps:
            cap = min([cap] + caps)
        st.cap = max(1, cap)
        self._log("cap", seat=st.defender, cap=st.cap)

    def _on_defend(self, action: Defend) -> None:
        st = self.state
        seat = st.defender
        pair = st.pairs[action.target]
        assert pair.defence is None
        card = action.card
        st.hands[seat].remove(card)
        pair.defence = card
        pair.defender = seat
        st.defended_count += 1
        st.has_defended = True
        st.beaten[seat] += 1  # T-19.3.4: the defender beat this attack
        self._log("defend", seat=seat, card=str(card), target=action.target)
        self._fire(
            "card_beaten",
            seat=seat,
            card=card,
            attack_card=pair.attack.card,
            attack_seat=pair.attack.seat,
        )
        if defence.all_defended(st):
            returned = defence.discard_beaten(st)
            self._log("discard", returned=returned)
            self._end_turn(success=True)
        elif st.defended_count >= st.cap:
            # Success trigger at the cap (T-06.4.2): the undefended excess
            # returns to its owners (T-06.6.2, T-06.7.1) before the draw
            # queue is built (T-06.7.2).
            returned = defence.discard_beaten(st)
            self._log("return_excess", count=returned)
            self._end_turn(success=True)
        else:
            self._open_offer_round()  # a new round after each defence card

    def _on_take(self) -> None:
        st = self.state
        seat = st.defender
        cards = [p.attack.card for p in st.pairs]
        cards += [p.defence for p in st.pairs if p.defence is not None]
        taken = defence.take_all(st, seat)
        st.taken[seat] += taken  # T-19.3.4: cards taken into the taker's hand
        for card in cards:
            self._note_hand_change(seat, card)
        self._log("take", seat=seat, count=taken, cards=[str(c) for c in cards])
        self._fire("take", taker=seat, lead_attacker=st.lead_attacker, cards=cards)
        self._end_turn(success=False)

    def _on_transfer(self, card: Card, to: int, mode: str) -> None:
        st = self.state
        seat = st.defender
        st.hands[seat].remove(card)
        if mode == "reveal":
            st.revealed.append((card, seat))
            self._log("reveal", seat=seat, card=str(card), to=to)
        else:
            st.discard.append(card)
            self._log("transfer", seat=seat, card=str(card), to=to, mode=mode)
        st.defender = to
        st.has_defended = False
        st.defended_count = 0
        self._fire("transfer", frm=seat, to=to, card=card, mode=mode)
        self._refresh_cap()  # recompute the cap for the new defender (T-07.4.1)

    def _end_turn(self, success: bool) -> None:
        st = self.state
        if success:
            self._fire(
                "turn_success", lead_attacker=st.lead_attacker, defender=st.defender
            )
        # Seats that emptied their hands while the deck is gone are out
        # (S-04.6); record them before the refill.
        for seat in range(st.n_players):
            if not st.hands[seat] and not st.deck and seat not in st.out_order:
                st.out_order.append(seat)
                self._log("out", seat=seat)
        # Revealed trumps leave the table at the end of the turn
        # (T-07.3.2, S-07.3).
        for card, seat in st.revealed:
            st.discard.append(card)
            self._log("revealed_discard", seat=seat, card=str(card))
        st.revealed = []
        # The draw queue (S-04.4, T-04.4.2): the defender first, then the
        # others clockwise from the attacker - the attacker draws last.
        order = [st.defender]
        for step in range(1, st.n_players + 1):
            seat = (st.attacker + step) % st.n_players
            if seat != st.defender:
                order.append(seat)
        for seat in order:
            target = self.refill_target(seat)
            while len(st.hands[seat]) < target and st.deck:
                self._draw_into(seat, 1, hook=True)
        if not st.deck and not st.deck_was_empty:
            st.deck_was_empty = True
            self._log("deck_empty")
            self._fire("deck_empty")
        self._fire(
            "turn_end",
            success=success,
            lead_attacker=st.lead_attacker,
            defender=st.defender,
            deck_empty=not st.deck,
        )
        knowledge.sync_knowledge(st)
        check_conservation(st)
        # End-of-game check (T-04.5.1).
        holders = st.holders()
        if not st.deck and len(holders) <= 1:
            st.finished = True
            st.phase = "over"
            st.durak = holders[0] if holders else None
            order = list(st.out_order)
            if st.durak is not None and st.durak not in order:
                order.append(st.durak)
            st.finishing_order = order
            self._log("game_over", durak=st.durak, order=list(order))
        else:
            roles.resolve_next_roles(st)
            st.turn_number += 1
            st.pairs = []
            st.attack_order = []
            st.ranks_in_play = set()
            st.defended_count = 0
            st.has_defended = False
            st.phase = "lead"
            self._log(
                "turn_start",
                turn_number=st.turn_number,
                attacker=st.attacker,
                defender=st.defender,
            )
            self._fire(
                "turn_start",
                turn_number=st.turn_number,
                attacker=st.attacker,
                defender=st.defender,
            )

    # -- introspection ---------------------------------------------------
    def state_hash(self) -> str:
        from .events import state_hash

        return state_hash(self.state)

    def action_log(self) -> list[dict]:
        """The event log so far (T-08.2.1, append-only)."""
        return list(self.events)
