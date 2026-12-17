"""Game object: seeded setup, an append-only event log and replay (S-08.2).

Seed + player count + the list of accepted actions fully determine a game,
so replaying them reproduces the exact final state (same state hash).
"""

from durak_engine.actions import IllegalAction
from durak_engine.legal import legal_options
from durak_engine.rules import play, validate
from durak_engine.state import OVER, GameState, new_game, state_hash
from durak_engine.views import SeatView, view_for


class Game:
    def __init__(self, players: int, seed: int):
        self.players = players
        self.seed = seed
        self.state: GameState = new_game(players, seed)
        self.log: list = []                       # accepted actions only, in order

    # --- playing -------------------------------------------------------------------
    def check(self, action) -> str | None:
        """Reason code if `action` would be rejected, else None. Changes nothing."""
        return validate(self.state, action)

    def play(self, action) -> None:
        """Apply an action; rejected actions raise IllegalAction and are not logged."""
        play(self.state, action)                  # raises before any change if illegal
        self.log.append(action)

    def try_play(self, action) -> str | None:
        """Like play(), but returns the reason code instead of raising."""
        try:
            self.play(action)
            return None
        except IllegalAction as err:
            return err.reason

    # --- queries -----------------------------------------------------------------
    @property
    def over(self) -> bool:
        return self.state.phase == OVER

    @property
    def durak(self) -> int | None:
        return self.state.durak

    @property
    def to_act(self) -> int | None:
        return self.state.to_act

    def legal(self) -> list:
        return legal_options(self.state)

    def view(self, seat: int) -> SeatView:
        return view_for(self.state, seat)

    def hash(self) -> str:
        return state_hash(self.state)

    # --- replay ------------------------------------------------------------------
    @classmethod
    def replay(cls, players: int, seed: int, actions) -> "Game":
        game = cls(players, seed)
        for action in actions:
            game.play(action)
        return game
