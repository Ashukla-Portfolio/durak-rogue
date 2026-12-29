"""Seat controllers and the match runner (S-09.1, S-09.2, S-09.3).

A Match drives a Game: it asks the controller of the seat whose decision
it is for one action, checks the action is in the engine's legal list
(T-09.1.2), and plays it. AI controllers answer at once; the human
controller answers only when an action has been submitted to it (the UI
binds one per seat, S-09.2).

The stall detector (T-09.3.2) counts visits to each slow-changing
configuration; a configuration visited more than `repeat_limit` times
forces its least-used action, so bots break repeated positions
(T-09.3.3) and every match terminates. The mechanism is the same one the
random driver uses (durak_engine.simulate).
"""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from typing import Any

from durak_engine.actions import Action
from durak_engine.game import Game
from durak_engine.hooks import HookBus
from durak_engine.views import view_for

MAX_ACTIONS = 20000  # action-limit invariant (T-08.4.2)
REPEAT_LIMIT = 6  # visits to one configuration before forcing variety


class IllegalActionError(ValueError):
    """An agent returned an action the engine does not offer (T-09.1.2)."""


class StalemateError(RuntimeError):
    """The match hit the action limit without finishing: a provably
    unfinishable deal (two takers with mutually unbeatable cards and the
    deck gone - the same class as the documented 2-player seed 9, S-08.4).
    The benchmark counts these instead of crashing; the gates skip the
    known seeds, as the random driver's gate does."""


def config_key(st) -> tuple:
    """The stall-detection key: the slow-changing *shape* of the position -
    hand sizes, roles, phase, deck count - not the exact cards. A two-taker
    endgame loop revisits the same shape with different card identities
    (the taken cards keep cycling), so an exact-card key never fires while
    the shape-level key does (T-09.3.2)."""
    return (
        tuple(len(h) for h in st.hands),
        st.attacker,
        st.defender,
        st.phase,
        len(st.deck),
    )


def action_key(action: Action) -> str:
    if hasattr(action, "card"):
        return f"{type(action).__name__}:{action.card}"
    return type(action).__name__


class AIController:
    """Binds an agent to a seat (S-09.2): act(view, legal) -> action."""

    def __init__(self, agent: Any):
        self.agent = agent

    def act(self, view, legal: list[Action]) -> Action:
        return self.agent.act(view, legal)


class HumanController:
    """Queue-based controller for the UI and hot-seat (S-09.2). The UI
    submits actions for the seat; act() returns the next submitted one.
    act() raises when nothing has been submitted - the UI runs its own
    event loop and only submits on a click."""

    def __init__(self) -> None:
        self._queue: deque = deque()

    def submit(self, action: Action) -> None:
        self._queue.append(action)

    @property
    def pending(self) -> int:
        return len(self._queue)

    def act(self, view, legal: list[Action]) -> Action:
        if not self._queue:
            raise RuntimeError("no action submitted for the human seat")
        action = self._queue.popleft()
        if action not in legal:
            raise IllegalActionError(f"submitted illegal action: {action!r}")
        return action


class ScriptedController:
    """Tests: plays a fixed list of actions, then falls back to legal[0]."""

    def __init__(self, script: list[Action]):
        self.script = list(script)
        self.pos = 0

    def act(self, view, legal: list[Action]) -> Action:
        if self.pos < len(self.script):
            action = self.script[self.pos]
            self.pos += 1
        else:
            action = legal[0]
        if action not in legal:
            raise IllegalActionError(f"scripted action illegal: {action!r}")
        return action


class Match:
    """Drives one seeded match to its end (S-09.1).

    Every returned action is validated against the engine's legal list
    (T-09.1.2); the stall detector forces variety in configurations
    visited more than `repeat_limit` times (T-09.3.2, T-09.3.3); the
    action limit and the per-step invariants of the random driver apply
    here too (T-08.4.2).
    """

    def __init__(
        self,
        seed: int,
        n_players: int,
        controllers: list,
        bus: HookBus | None = None,
        max_actions: int = MAX_ACTIONS,
        repeat_limit: int = REPEAT_LIMIT,
    ):
        if len(controllers) != n_players:
            raise ValueError("one controller per seat")
        self.seed = seed
        self.n_players = n_players
        self.game = Game(seed, n_players, bus)
        self.controllers = controllers
        self.max_actions = max_actions
        self.repeat_limit = repeat_limit
        self.steps = 0
        self.history: list[tuple[int, Action]] = []  # (seat, action played)
        self._visits: Counter = Counter()
        self._choices: dict = defaultdict(Counter)

    def run(self) -> Game:
        game = self.game
        while not game.state.finished:
            seat = game.decision_seat()
            assert seat is not None, "no decision seat in a live phase"
            view = view_for(game, seat)
            legal = view.legal
            if not legal:
                raise RuntimeError(
                    f"seed {self.seed}: no legal actions at step {self.steps}"
                )
            action = self.controllers[seat].act(view, legal)
            if action not in legal:
                raise IllegalActionError(
                    f"seat {seat} returned {action!r}, not in the legal list"
                )
            key = config_key(game.state)
            self._visits[key] += 1
            if self._visits[key] > self.repeat_limit:
                # Stall detector (T-09.3.2): force the least-used action
                # for this configuration, deterministic tie-break
                # (T-09.3.3: bots break repeated positions).
                used = self._choices[key]
                action = min(legal, key=lambda a: (used.get(action_key(a), 0), repr(a)))
            self._choices[key][action_key(action)] += 1
            self.history.append((seat, action))
            game.apply(action)
            self.steps += 1
            st = game.state
            assert st.durak is None or st.finishing_order.count(st.durak) <= 1
            assert len(set(st.out_order)) == len(st.out_order)
            if self.steps > self.max_actions:
                raise StalemateError(
                    f"seed {self.seed}: action limit {self.max_actions} exceeded"
                )
        return game