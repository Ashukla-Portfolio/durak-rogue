"""Opponent agents (F-10): a random-legal benchmark agent and the heuristic AI.

Interface (S-09.1): an agent has one method, act(view, legal) -> action.
`view` is the seat's SeatView and `legal` is the engine's legal-option list;
the agent must return one concrete action covered by that list.

Bot rule (project decision): a bot reveals a given card at most twice per
turn. Reveals are public, so the bot counts its own in view.revealed.
"""

import random

from durak_engine import actions as A
from durak_engine.legal import AttackOption, TransferOption, random_choice
from durak_engine.sim import MAX_BOT_REVEALS
from durak_engine.state import DEFEND, OFFER, OPEN
from durak_engine.cards import beats

HIGH_TRUMP = 12          # a trump of Queen or higher is worth keeping early on
LOW_RANK = 10            # non-trump cards up to 10 are cheap to throw in


def bot_options(view, legal: list) -> list:
    """Legal options minus reveals this bot has already used twice this turn."""
    def used(card):
        return sum(1 for seat, c in view.revealed if seat == view.seat and c == card)
    return [o for o in legal if not (isinstance(o, A.Reveal) and used(o.card) >= MAX_BOT_REVEALS)]


def cost(card, trump: str) -> int:
    """How valuable a card is to keep: rank, plus a large bonus for trumps."""
    return card.rank + (20 if card.suit == trump else 0)


class RandomAgent:
    """Picks uniformly among legal options (T-10.1.1)."""
    name = "random"

    def __init__(self, seed: int = 0):
        self.rng = random.Random(seed)

    def act(self, view, legal):
        return random_choice(self.rng.choice(bot_options(view, legal)), self.rng)


class HeuristicAgent:
    """Rule-of-thumb opponent. Each decision area can be switched off (then it
    plays randomly there), which the S-10.2 to S-10.4 benchmarks use."""
    name = "heuristic"

    def __init__(self, seed: int = 0, defence: bool = True, attack: bool = True, transfer: bool = True):
        self.rng = random.Random(seed)
        self.use_defence, self.use_attack, self.use_transfer = defence, attack, transfer

    def act(self, view, legal):
        legal = bot_options(view, legal)
        if view.phase == OPEN:
            return self.open_attack(view, legal) if self.use_attack else self.random(legal)
        if view.phase == OFFER:
            return self.pile_on(view, legal) if self.use_attack else self.random(legal)
        if view.phase == DEFEND:
            return self.defender_move(view, legal)
        return self.random(legal)

    def random(self, options):
        return random_choice(self.rng.choice(options), self.rng)

    # --- attacking (S-10.3) ---------------------------------------------------------
    def open_attack(self, view, legal):
        """T-10.3.1: lead with the lowest non-trump rank (trumps only if nothing else)."""
        pool = legal[0].pool
        plain = [c for c in pool if c.suit != view.trump] or list(pool)
        rank = min(plain, key=lambda c: cost(c, view.trump)).rank
        group = sorted((c for c in plain if c.rank == rank), key=lambda c: cost(c, view.trump))
        room = min(6, view.hand_sizes[view.defender])
        if rank > LOW_RANK and view.deck_count > 0:
            room = 1                                   # keep high cards early; lead one
        return A.Attack(view.seat, tuple(group[:room]))

    def pile_on(self, view, legal):
        """T-10.3.2: add cheap matching cards, never more than the defender must face."""
        options = [o for o in legal if isinstance(o, AttackOption)]
        undefended = sum(1 for _, _, d in view.table if d is None)
        room = view.cap - view.defences - undefended
        if not options or room <= 0:
            return A.Pass(view.seat)
        cheap = [c for c in options[0].pool
                 if c.suit != view.trump and (c.rank <= LOW_RANK or view.deck_count == 0)]
        if not cheap:
            return A.Pass(view.seat)
        cheap.sort(key=lambda c: cost(c, view.trump))
        return A.Attack(view.seat, tuple(cheap[:room]))

    # --- defending (S-10.2, S-10.4) -----------------------------------------------------
    def defender_move(self, view, legal):
        if self.use_transfer:
            move = self.transfer_move(view, legal)
            if move:
                return move
        else:
            pick = self.rng.choice(legal)              # transfer decision left to chance
            if isinstance(pick, (TransferOption, A.Reveal)):
                return random_choice(pick, self.rng)
        if self.use_defence:
            return self.defend_or_take(view, legal)
        return self.random([o for o in legal if isinstance(o, (A.Defend, A.Take))])

    def transfer_move(self, view, legal):
        """T-10.4.1 / T-10.4.2: a reveal is free, so prefer it; otherwise pass the
        attack on with the cheapest non-trump card of the rank."""
        reveals = [o for o in legal if isinstance(o, A.Reveal)]
        if reveals:
            return reveals[0]
        for option in legal:
            if isinstance(option, TransferOption):
                plain = [c for c in option.pool if c.suit != view.trump]
                if plain:
                    return A.Transfer(view.seat, (min(plain, key=lambda c: c.rank),))
        return None

    def defence_plan(self, view):
        """T-10.2.1: match each open attack with the cheapest card that beats it,
        hardest attacks first. Returns [(card, target)] for as many as the cap needs."""
        open_attacks = [(i, a) for i, (a, _, d) in enumerate(view.table) if d is None]
        need = min(len(open_attacks), view.cap - view.defences)
        hand = sorted(view.hand, key=lambda c: cost(c, view.trump))
        # Hardest first: the attack with the fewest cards able to beat it.
        open_attacks.sort(key=lambda ia: (sum(beats(c, ia[1], view.trump) for c in hand),
                                          -cost(ia[1], view.trump)))
        plan, used = [], set()
        for target, attack in open_attacks:
            if len(plan) == need:
                break
            card = next((c for c in hand if c not in used and beats(c, attack, view.trump)), None)
            if card is not None:                       # unbeatable ones are skipped: above the
                plan.append((card, target))            # cap the defender picks which to beat (R-07)
                used.add(card)
        return plan, need

    def defend_or_take(self, view, legal):
        """T-10.2.2: defend when every needed attack can be beaten, unless that costs
        a high trump early on for a small pile; otherwise take."""
        plan, need = self.defence_plan(view)
        if len(plan) < need or not plan:
            return A.Take(view.seat)
        high_trumps = sum(1 for card, _ in plan if card.suit == view.trump and card.rank >= HIGH_TRUMP)
        if high_trumps and view.deck_count >= 10 and len(view.table) <= 2:
            return A.Take(view.seat)
        card, target = plan[0]
        return A.Defend(view.seat, card, target)
