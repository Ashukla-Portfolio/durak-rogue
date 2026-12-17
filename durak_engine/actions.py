"""Player actions and rejection reason codes.

Every action names the seat that takes it. Attack and Transfer carry one or
more cards; Defend and Reveal carry exactly one.

Actions are frozen dataclasses (not tuples) so that different action types
never compare equal: Pass(1) != Take(1).
"""

from dataclasses import dataclass

from durak_engine.cards import Card, parse_card


@dataclass(frozen=True)
class Attack:
    """Open the turn, or add cards during a pile-on offer (several cards allowed)."""
    seat: int
    cards: tuple[Card, ...]


@dataclass(frozen=True)
class Pass:
    """Decline a pile-on offer."""
    seat: int


@dataclass(frozen=True)
class Defend:
    """Beat the attack at table index `target` with `card`."""
    seat: int
    card: Card
    target: int


@dataclass(frozen=True)
class Take:
    """The defender picks up every card in play (failed defence)."""
    seat: int


@dataclass(frozen=True)
class Transfer:
    """Pass the attack on by playing cards of the rank in play (R-10)."""
    seat: int
    cards: tuple[Card, ...]


@dataclass(frozen=True)
class Reveal:
    """Pass the attack on by showing a trump of the rank in play (R-11)."""
    seat: int
    card: Card


ACTION_TYPES = {"attack": Attack, "pass": Pass, "defend": Defend,
                "take": Take, "transfer": Transfer, "reveal": Reveal}
TYPE_NAMES = {cls: name for name, cls in ACTION_TYPES.items()}

# Rejection reason codes
NOT_YOUR_TURN = "NOT_YOUR_TURN"          # not this seat's move
NOT_ELIGIBLE = "NOT_ELIGIBLE"            # defender, or too far from the defender, to add cards
EMPTY_ACTION = "EMPTY_ACTION"            # no cards given
CARD_NOT_IN_HAND = "CARD_NOT_IN_HAND"    # a card is not held (or listed twice)
MIXED_RANKS = "MIXED_RANKS"              # an opening of several cards must share one rank
RANK_NOT_IN_PLAY = "RANK_NOT_IN_PLAY"    # pile-on / transfer card rank is not on the table
NO_SUCH_ATTACK = "NO_SUCH_ATTACK"        # defend target index does not exist
ALREADY_DEFENDED = "ALREADY_DEFENDED"    # that attack already has a defence card
DOES_NOT_BEAT = "DOES_NOT_BEAT"          # the defence card is not strong enough (R-08)
DEFENCE_STARTED = "DEFENCE_STARTED"      # transfers are only allowed before any defence
NOT_TRUMP = "NOT_TRUMP"                  # only a trump can be revealed
NO_NEXT_DEFENDER = "NO_NEXT_DEFENDER"    # nobody else holds cards to receive a transfer
GAME_OVER = "GAME_OVER"                  # the game has ended


class IllegalAction(Exception):
    """Raised when an action is played that the rules reject."""

    def __init__(self, reason: str, action=None):
        super().__init__(f"{reason}: {action}")
        self.reason = reason
        self.action = action


def action_to_dict(action) -> dict:
    data = {"type": TYPE_NAMES[type(action)], "seat": action.seat}
    if isinstance(action, (Attack, Transfer)):
        data["cards"] = [str(c) for c in action.cards]
    if isinstance(action, (Defend, Reveal)):
        data["card"] = str(action.card)
    if isinstance(action, Defend):
        data["target"] = action.target
    return data


def action_from_dict(data: dict):
    cls = ACTION_TYPES[data["type"]]
    if cls in (Attack, Transfer):
        return cls(data["seat"], tuple(parse_card(c) for c in data["cards"]))
    if cls is Defend:
        return Defend(data["seat"], parse_card(data["card"]), data["target"])
    if cls is Reveal:
        return Reveal(data["seat"], parse_card(data["card"]))
    return cls(data["seat"])
