"""Seat controllers and the match runner (S-09.1, S-09.2, S-09.3).

A Match drives a Game: it asks the controller of the seat to act for one
action, checks the action is legal, and plays it. AI controllers answer at
once; human controllers answer only when the UI has submitted an action.
"""

from collections import deque

from durak_engine.game import Game
from durak_engine.legal import option_allows
from durak_engine.sim import MAX_ACTIONS


class IllegalAgentAction(Exception):
    """An agent returned an action that is not in its legal list."""


class StallError(Exception):
    """A game passed the harness action limit without ending."""


class AIController:
    is_human = False

    def __init__(self, agent):
        self.agent = agent

    def next_action(self, view, legal):
        return self.agent.act(view, legal)


class HumanController:
    """Holds actions submitted by the UI (or a test) until the match asks."""
    is_human = True

    def __init__(self):
        self.pending = deque()

    def submit(self, action) -> None:
        self.pending.append(action)

    def next_action(self, view, legal):
        return self.pending.popleft() if self.pending else None


class Match:
    def __init__(self, game: Game, controllers: list, max_actions: int = MAX_ACTIONS):
        if len(controllers) != game.players:
            raise ValueError("one controller per seat is required")
        self.game = game
        self.controllers = controllers
        self.max_actions = max_actions

    @property
    def waiting_for_human(self) -> bool:
        seat = self.game.to_act
        return seat is not None and self.controllers[seat].is_human and not self.controllers[seat].pending

    def step(self) -> bool:
        """Play one action if the seat to act has one ready. Returns True if played."""
        if self.game.over:
            return False
        if len(self.game.log) >= self.max_actions:
            raise StallError(f"no result after {self.max_actions} actions; seat {self.game.to_act} was to act")
        seat = self.game.to_act
        legal = self.game.legal()
        action = self.controllers[seat].next_action(self.game.view(seat), legal)
        if action is None:
            return False                                   # waiting for a human
        if getattr(action, "seat", None) != seat or not any(option_allows(o, action) for o in legal):
            raise IllegalAgentAction(f"seat {seat} returned an illegal action: {action}")
        self.game.play(action)
        return True

    def run(self) -> None:
        """Play until the game ends or a human must act."""
        while self.step():
            pass


def play_match(players: int, seed: int, agents: list, max_actions: int = MAX_ACTIONS) -> Game:
    """Play a whole game with one agent per seat; returns the finished Game."""
    match = Match(Game(players, seed), [AIController(a) for a in agents], max_actions)
    match.run()
    return match.game
