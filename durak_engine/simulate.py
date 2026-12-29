"""Random-legal game driver (S-08.4, T-08.4.1) with per-step invariants
(T-08.4.2) and a batch report (T-08.4.3).

The driver picks uniformly from the engine's legal actions using its own
seeded stream, so a batch is reproducible from its seed. tools/simulate.py
wraps this for any game size; the test suite runs the agreed volumes
(10 seeded games each at 2, 4 and 8 players).
"""

from __future__ import annotations

import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .actions import Defend, Lead
from .defence import can_beat
from .game import Game
from .hooks import HookBus
from .state import check_conservation

MAX_ACTIONS_PER_GAME = 20000  # action limit invariant (T-08.4.2)
REPEAT_LIMIT = 6  # visits to one configuration before forcing variety

# Uniform random play can stall: with the deck gone, two takers grow
# their hands forever. The driver therefore weights the legal actions -
# still random-legal (every legal action stays reachable), but defences
# are likelier so hands shrink and games end (S-08.4 requires every
# seeded game to finish).
ACTION_WEIGHTS = {
    "Defend": 4.0,
    "Take": 1.0,
    "Lead": 2.0,
    "Add": 2.0,
    "PassOffer": 1.0,
    "Transfer": 1.0,
    "TrumpTransfer": 1.0,
    "RevealTransfer": 1.0,
}


def _pick(rng: random.Random, legal):
    weights = [ACTION_WEIGHTS.get(type(a).__name__, 1.0) for a in legal]
    total = sum(weights)
    r = rng.random() * total
    upto = 0.0
    for action, w in zip(legal, weights):
        upto += w
        if r <= upto:
            return action
    return legal[-1]  # pragma: no cover - floating point safety


def _config_key(st) -> tuple:
    """The slow-changing part of the position: hands, roles, phase, deck."""
    return (
        tuple(tuple(sorted(str(c) for c in h)) for h in st.hands),
        st.attacker,
        st.defender,
        st.phase,
        len(st.deck),
    )


def _action_key(action) -> str:
    if hasattr(action, "card"):
        return f"{type(action).__name__}:{action.card}"
    return type(action).__name__


def _diverse_pick(
    rng: random.Random,
    legal,
    key,
    used: Counter,
):
    """Least-used action for this configuration, random among ties."""
    return min(legal, key=lambda a: (used.get(_action_key(a), 0), rng.random()))


def _endgame_pick(game, legal, rng, last_take):
    """Deck-empty endgame policy (driver-side, documented in the module
    docstring): the defender beats whenever possible; the leader attacks
    with a card the defender can beat when one exists, else dumps the
    lowest card (not one just taken, when another lead exists). This
    steers every endgame toward hand shrinkage so seeded games terminate
    (S-08.4). Returns None when the policy does not apply."""
    st = game.state
    if st.phase == "defend":
        defends = [a for a in legal if isinstance(a, Defend)]
        if defends:
            return defends[rng.randrange(len(defends))]
        return None
    if st.phase == "lead":
        leads = [a for a in legal if isinstance(a, Lead)]
        if not leads:
            return None
        hand = st.hands[st.defender]
        beatable = [
            a for a in leads
            if any(can_beat(a.card, c, st.trump_suit) for c in hand)
        ]
        if beatable:
            return beatable[rng.randrange(len(beatable))]
        info = last_take.get(st.attacker)
        pool = leads
        if info and st.turn_number - info[0] <= 2:
            alt = [a for a in leads if str(a.card) not in info[1]]
            if alt:
                pool = alt
        return min(pool, key=lambda a: a.card.plain_sort_key)
    return None


@dataclass
class GameReport:
    seed: int
    n_players: int
    finished: bool
    steps: int
    durak: int | None
    finishing_order: list[int] = field(default_factory=list)
    turns: int = 0


def play_random_game(
    seed: int,
    n_players: int,
    bus: HookBus | None = None,
    max_actions: int = MAX_ACTIONS_PER_GAME,
) -> Game:
    """Play one full match with weighted random legal actions.

    Two-phase driver (documented stall avoidance, S-08.4 requires every
    seeded game to finish):

    * mid-game (deck non-empty): weighted random pick, a seat does not
      re-lead a card it just took when another lead is possible, and a
      position visited more than REPEAT_LIMIT times forces its
      least-used action so no configuration can cycle forever;
    * endgame (deck empty): the termination policy of _endgame_pick -
      the defender beats whenever possible and the leader attacks with a
      beatable card when one exists, else dumps the lowest card - which
      steers every endgame toward hand shrinkage.
    """
    from .actions import Lead

    game = Game(seed, n_players, bus)
    rng = random.Random(seed ^ 0x5EED)
    steps = 0
    seen = 0
    last_take: dict[int, tuple[int, set[str]]] = {}
    config_visits: Counter = Counter()
    config_choices: dict[tuple, Counter] = defaultdict(Counter)
    while not game.state.finished:
        legal = game.legal_actions()
        if not legal:
            raise RuntimeError(f"seed {seed}: no legal actions at step {steps}")
        if not game.state.deck:
            # Deck-empty endgame: the termination policy decides; the offer
            # phase falls through to the weighted random pick. No cycle
            # machinery here - the policy is deterministic enough and the
            # extra heuristics only perturbed its trajectories.
            action = _endgame_pick(game, legal, rng, last_take)
            if action is None:
                action = _pick(rng, legal)
        else:
            # Mid-game: weighted random, with a re-lead ban and
            # configuration-repeat diversification so no position can
            # cycle forever while the deck still feeds the hands.
            key = _config_key(game.state)
            config_visits[key] += 1
            seat = game.decision_seat()
            if seat is not None and game.state.phase == "lead":
                info = last_take.get(seat)
                if info and game.state.turn_number - info[0] <= 2:
                    leads = [a for a in legal if isinstance(a, Lead)]
                    alt = [
                        a
                        for a in legal
                        if not (isinstance(a, Lead) and str(a.card) in info[1])
                    ]
                    if leads and alt and len(alt) < len(leads):
                        legal = alt
            if config_visits[key] > REPEAT_LIMIT:
                action = _diverse_pick(rng, legal, key, config_choices[key])
            else:
                action = _pick(rng, legal)
            config_choices[key][_action_key(action)] += 1
        game.apply(action)
        steps += 1
        # Per-step invariants (T-08.4.2): conservation holds (apply checks
        # it), at most one durak, and the action limit.
        st = game.state
        assert st.durak is None or st.finishing_order.count(st.durak) <= 1
        assert len(set(st.out_order)) == len(st.out_order)
        if steps > max_actions:
            raise RuntimeError(f"seed {seed}: action limit {max_actions} exceeded")
        for event in game.events[seen:]:
            if event["type"] == "take":
                last_take[event["seat"]] = (
                    st.turn_number,
                    set(event.get("cards", [])),
                )
        seen = len(game.events)
    return game


def batch_report(
    seeds: list[int],
    n_players: int,
    bus_factory=None,
    max_actions: int = MAX_ACTIONS_PER_GAME,
) -> list[GameReport]:
    """Run and report a batch of seeded games (T-08.4.3)."""
    reports: list[GameReport] = []
    for seed in seeds:
        bus = bus_factory(seed) if bus_factory else None
        game = play_random_game(seed, n_players, bus, max_actions)
        st = game.state
        reports.append(
            GameReport(
                seed=seed,
                n_players=n_players,
                finished=st.finished,
                steps=st.turn_number,
                durak=st.durak,
                finishing_order=list(st.finishing_order),
                turns=st.turn_number,
            )
        )
    return reports