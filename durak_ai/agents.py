"""Opponent agents (F-09, F-10, F-32).

Interface (S-09.1, T-09.1.1): an agent has one method,
`act(view, legal) -> action`. `view` is the seat's PlayerView
(durak_engine.views) and `legal` is the engine's legal-action list; the
agent must return one concrete action covered by that list. The Match
runner validates every returned action (T-09.1.2).

The heuristic agent's known-card layer (S-32.1, v14) only fires when the
seat actually has known cards: with none it plays exactly as before, so
the benchmarks are identical without items (F-32).
"""

from __future__ import annotations

import random

from durak_engine.actions import Action, Add, Defend, PassOffer, Take
from durak_engine.defence import can_beat
from durak_engine.views import PlayerView

HIGH_TRUMP = 12  # a trump of Queen or higher is worth keeping early on
LOW_RANK = 10  # non-trump cards up to 10 are cheap to throw in


def cost(card, trump) -> int:
    """How valuable a card is to keep: its rank, plus a large bonus for
    trumps."""
    return int(card.rank) + (20 if card.is_trump(trump) else 0)


class RandomAgent:
    """Picks uniformly among the legal options (T-10.1.1, S-10.1) - the
    canonical random-legal benchmark agent. Uniform play can stall on the
    rare unfinishable deal (S-08.4 class); the Match stall detector and
    the benchmark's stalemate count handle those."""

    name = "random"

    def __init__(self, seed: int = 0):
        self.rng = random.Random(seed)

    def act(self, view: PlayerView, legal: list[Action]) -> Action:
        return legal[self.rng.randrange(len(legal))]


class HeuristicAgent:
    """Rule-of-thumb opponent (F-10). Each decision area can be switched
    off (then it plays randomly there), which the S-10.2 to S-10.4
    ablation benchmarks use.

    Attack (S-10.3, T-10.3.1, T-10.3.2): lead the lowest non-trump rank;
    pile on cheap matching cards, never more than the defender must face.
    Defence (S-10.2, T-10.2.1, T-10.2.2): beat the hardest attacks first
    with the cheapest cards that beat them; take when the plan cannot
    cover, or when beating a small pile would cost a high trump early.
    Transfer (S-10.4, T-10.4.1, T-10.4.2): pass the attack on with a
    plain card of the rank in play before spending a trump; a trump of
    the rank in play is discarded rather than revealed when both are
    offered (T-07.2.1 pairs them; the hidden discard leaks no
    information). Known cards (S-32.1): lead and pile on ranks the
    defender is known not to beat, and take at once when the lead
    attacker is known to hold two or more cheap cards the hand cannot
    beat.
    """

    name = "heuristic"

    def __init__(
        self,
        seed: int = 0,
        defence: bool = True,
        attack: bool = True,
        transfer: bool = True,
        known: bool = True,
        known_take: bool = True,
    ):
        self.rng = random.Random(seed)
        self.use_defence = defence
        self.use_attack = attack
        self.use_transfer = transfer
        self.use_known = known
        self.use_known_take = known_take

    def random(self, options: list[Action]) -> Action:
        return options[self.rng.randrange(len(options))]

    def act(self, view: PlayerView, legal: list[Action]) -> Action:
        if view.phase == "lead":
            return self.open_attack(view, legal) if self.use_attack else self.random(legal)
        if view.phase == "offer":
            return self.pile_on(view, legal) if self.use_attack else self.random(legal)
        if view.phase == "defend":
            return self.defender_move(view, legal)
        return self.random(legal)  # pragma: no cover - only a finished game

    # -- attacking (S-10.3) ---------------------------------------------------
    def open_attack(self, view: PlayerView, legal: list[Action]) -> Action:
        """T-10.3.1: lead with the lowest non-trump rank (trumps only if
        nothing else). A high lead (above LOW_RANK) with cards left in the
        deck is led on its own - the pile-ons then go through the offer
        round like everyone else's. With known cards (S-32.1): lead the
        cheapest card of 10 or lower the defender is known not to beat; in
        the deck-empty endgame, lead a card the defender is known to beat
        when one exists (the driver's endgame policy, durak_engine.
        simulate._endgame_pick) - a beaten lead is discarded and the hands
        shrink, which is the only way out of an endgame stalemate."""
        trump = view.trump_suit
        if self.use_known:
            known_def = view.known.get(view.defender, [])
            if known_def:
                if view.deck_count == 0:
                    beatable = [
                        a for a in legal
                        if any(can_beat(a.card, d, trump) for d in known_def)
                    ]
                    if beatable:
                        return min(beatable, key=lambda a: cost(a.card, trump))
                else:
                    cheap = [
                        a for a in legal
                        if not a.card.is_trump(trump)
                        and int(a.card.rank) <= LOW_RANK
                        and not any(can_beat(a.card, d, trump) for d in known_def)
                    ]
                    if cheap:
                        return min(cheap, key=lambda a: cost(a.card, trump))
        plain = [a for a in legal if not a.card.is_trump(trump)] or list(legal)
        return min(plain, key=lambda a: cost(a.card, trump))

    def pile_on(self, view: PlayerView, legal: list[Action]) -> Action:
        """T-10.3.2: add cheap matching cards, never more than the defender
        must face. Room is the defender's hand size minus the attacks still
        undefended: their hand is fixed while offers go round (the defender
        can never add, T-05.5.1) and it equals the cap the defence phase
        will open with. With known cards (S-32.1): add cards the defender
        is known not to beat first, at any rank."""
        adds = [a for a in legal if isinstance(a, Add)]
        if not adds:
            return PassOffer()
        undefended = sum(1 for _a, _s, d, _ds in view.pairs if d is None)
        room = view.hand_sizes[view.defender] - undefended
        if room <= 0:
            return PassOffer()
        trump = view.trump_suit
        if self.use_known:
            known_def = view.known.get(view.defender, [])
            if known_def:
                unbeatable = [
                    a for a in adds
                    if not any(can_beat(a.card, d, trump) for d in known_def)
                ]
                if unbeatable:
                    plain = [a for a in unbeatable if not a.card.is_trump(trump)]
                    pool = sorted(plain or unbeatable, key=lambda a: cost(a.card, trump))
                    return pool[0]
        cheap = [
            a for a in adds
            if not a.card.is_trump(trump)
            and (int(a.card.rank) <= LOW_RANK or view.deck_count == 0)
        ]
        if not cheap:
            return PassOffer()
        cheap.sort(key=lambda a: cost(a.card, trump))
        return cheap[0]

    # -- defending (S-10.2, S-10.4, S-32.1) ------------------------------------
    def defender_move(self, view: PlayerView, legal: list[Action]) -> Action:
        if view.deck_count == 0 and self.use_defence:
            # Endgame (deck gone): beating shrinks the table, a transfer at
            # least discards a card, taking grows the hand - in that order.
            # Without this the AI can take forever and the match never ends
            # (the random driver needed the same policy, durak_engine.simulate).
            defends = [a for a in legal if isinstance(a, Defend)]
            if defends:
                plan, _need = self.defence_plan(view)
                if plan:
                    card, target = plan[0]
                    return Defend(card, target)
                return defends[0]
            if self.use_transfer:
                move = self.transfer_move(view, legal)
                if move is not None:
                    return move
            return Take()
        if self.known_take(view):
            return Take()
        if self.use_transfer:
            move = self.transfer_move(view, legal)
            if move is not None:
                return move
        if self.use_defence:
            return self.defend_or_take(view, legal)
        return self.random([a for a in legal if isinstance(a, (Defend, Take))])

    def known_take(self, view: PlayerView) -> bool:
        """S-32.1: take at once when the lead attacker is known to hold two
        or more cheap cards the hand cannot beat - beating them (or spending
        trumps on the pile) only feeds an attacker who keeps reloading. It
        fires when the plan cannot cover every open attack anyway, or when
        covering it would cost a trump."""
        if not (self.use_known and self.use_known_take):
            return False
        known = view.known.get(view.lead_attacker, [])
        if not known:
            return False
        trump = view.trump_suit
        unbeaten = [
            c for c in known
            if int(c.rank) <= LOW_RANK and not any(can_beat(c, d, trump) for d in view.hand)
        ]
        if len(unbeaten) < 2:
            return False
        plan, need = self.defence_plan(view)
        if len(plan) < need:
            return True
        return any(card.is_trump(trump) for card, _target in plan)

    def defence_plan(self, view: PlayerView) -> tuple[list[tuple, int]]:
        """T-10.2.1: match each open attack with the cheapest card that beats
        it, hardest attacks first. Returns ([(card, target)], need) for as
        many as the cap still allows; `need` counts only the defences the
        seat itself has played this turn (a transfer resets them, T-07.1.3,
        and the cap is recomputed for the new defender, T-07.4.1)."""
        open_attacks = [
            (i, a) for i, (a, _s, d, _ds) in enumerate(view.pairs) if d is None
        ]
        mine = sum(
            1 for _a, _s, d, ds in view.pairs if d is not None and ds == view.seat
        )
        need = min(len(open_attacks), max(0, view.cap - mine))
        trump = view.trump_suit
        hand = sorted(view.hand, key=lambda c: cost(c, trump))
        # Hardest first: the attack with the fewest cards able to beat it.
        open_attacks.sort(
            key=lambda ia: (
                sum(1 for c in hand if can_beat(ia[1], c, trump)),
                -cost(ia[1], trump),
            )
        )
        plan: list[tuple] = []
        used: set = set()
        for target, attack in open_attacks:
            if len(plan) == need:
                break
            card = next(
                (c for c in hand if c not in used and can_beat(attack, c, trump)),
                None,
            )
            if card is not None:  # unbeatable ones are skipped: above the cap
                plan.append((card, target))  # the defender picks which
                used.add(card)  # to beat (R-07)
        return plan, need

    def defend_or_take(self, view: PlayerView, legal: list[Action]) -> Action:
        """T-10.2.2: defend when every needed attack can be beaten, unless
        that costs a high trump early on for a small pile; otherwise take."""
        plan, need = self.defence_plan(view)
        if len(plan) < need or not plan:
            return Take()
        trump = view.trump_suit
        high_trumps = sum(
            1 for card, _t in plan
            if card.is_trump(trump) and int(card.rank) >= HIGH_TRUMP
        )
        if high_trumps and view.deck_count >= 10 and len(view.pairs) <= 2:
            return Take()
        card, target = plan[0]
        return Defend(card, target)

    def transfer_move(self, view: PlayerView, legal: list[Action]) -> Action | None:
        """T-10.4.1 / T-10.4.2: pass the attack on with a plain card of the
        rank in play before spending a trump; a trump of the rank in play is
        discarded rather than revealed when both are offered (T-07.2.1 pairs
        them - T-07.3.1 - and the hidden discard leaks no information).
        The receiver is the seat holding the most cards - the attack is
        hardest to keep away from the table once it sits with the fullest
        hand; ties break by seat index, so the choice is deterministic."""
        from durak_engine.actions import RevealTransfer, Transfer, TrumpTransfer

        plain = [a for a in legal if isinstance(a, Transfer)]
        trump_discard = [a for a in legal if isinstance(a, TrumpTransfer)]
        reveals = [a for a in legal if isinstance(a, RevealTransfer)]
        for group in (plain, trump_discard, reveals):
            if group:
                return max(group, key=lambda a: (view.hand_sizes[a.to], -a.to))
        return None