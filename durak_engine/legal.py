"""Legal-action generator (S-08.1).

Multi-card choices would explode if listed one by one (a 20-card hand has
about a million subsets), so they are listed compactly as an option with a
card pool:

  AttackOption(seat, pool, single_rank)  - play any non-empty set of cards
                                           from `pool`; if single_rank, they
                                           must all share one rank (opening)
  TransferOption(seat, pool)             - transfer with any non-empty set
                                           of cards from `pool`

Pass, Take, Defend and Reveal are listed as concrete actions.
"""

import random
from itertools import combinations
from dataclasses import dataclass

from durak_engine import actions as A
from durak_engine.cards import Card, beats
from durak_engine.state import DEFEND, OFFER, OPEN, GameState, next_active, ranks_in_play, undefended


@dataclass(frozen=True)
class AttackOption:
    seat: int
    pool: tuple[Card, ...]
    single_rank: bool


@dataclass(frozen=True)
class TransferOption:
    seat: int
    pool: tuple[Card, ...]


def legal_options(state: GameState) -> list:
    """Everything the seat to act may do right now (empty when the game is over)."""
    seat = state.to_act
    if seat is None:
        return []
    hand = state.hands[seat]
    if state.phase == OPEN:
        return [AttackOption(seat, tuple(hand), single_rank=True)]
    if state.phase == OFFER:
        options = [A.Pass(seat)]
        in_play = ranks_in_play(state)
        pool = tuple(c for c in hand if c.rank in in_play)
        if pool:
            options.append(AttackOption(seat, pool, single_rank=False))
        return options
    if state.phase == DEFEND:
        options = [A.Take(seat)]
        for target in undefended(state):
            attack = state.table[target].attack
            options += [A.Defend(seat, c, target) for c in hand if beats(c, attack, state.trump)]
        if state.defences == 0 and next_active(state, seat) is not None:
            rank = state.table[0].attack.rank
            pool = tuple(c for c in hand if c.rank == rank)
            if pool:
                options.append(TransferOption(seat, pool))
            options += [A.Reveal(seat, c) for c in pool if c.suit == state.trump]
        return options
    return []


def option_allows(option, action) -> bool:
    """True if the concrete `action` is one of the choices `option` stands for."""
    if isinstance(option, AttackOption):
        if not isinstance(action, A.Attack) or action.seat != option.seat or not action.cards:
            return False
        if len(set(action.cards)) != len(action.cards) or not set(action.cards) <= set(option.pool):
            return False
        return not option.single_rank or len({c.rank for c in action.cards}) == 1
    if isinstance(option, TransferOption):
        return (isinstance(action, A.Transfer) and action.seat == option.seat and bool(action.cards)
                and len(set(action.cards)) == len(action.cards) and set(action.cards) <= set(option.pool))
    return option == action


def expand(option, max_size: int | None = None):
    """Yield the concrete actions an option stands for (subsets up to max_size cards)."""
    if not isinstance(option, (AttackOption, TransferOption)):
        yield option
        return
    groups = [option.pool]
    if isinstance(option, AttackOption) and option.single_rank:
        groups = [tuple(c for c in option.pool if c.rank == r) for r in sorted({c.rank for c in option.pool})]
    make = A.Attack if isinstance(option, AttackOption) else A.Transfer
    for group in groups:
        top = len(group) if max_size is None else min(max_size, len(group))
        for size in range(1, top + 1):
            for cards in combinations(group, size):
                yield make(option.seat, cards)


def random_choice(option, rng: random.Random):
    """Pick one concrete action from an option at random (used by random agents)."""
    if not isinstance(option, (AttackOption, TransferOption)):
        return option
    pool = list(option.pool)
    if isinstance(option, AttackOption) and option.single_rank:
        rank = rng.choice(pool).rank
        pool = [c for c in pool if c.rank == rank]
    size = rng.randint(1, len(pool))
    cards = tuple(rng.sample(pool, size))
    return A.Attack(option.seat, cards) if isinstance(option, AttackOption) else A.Transfer(option.seat, cards)
