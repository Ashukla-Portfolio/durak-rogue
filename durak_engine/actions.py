"""Action types exchanged between the engine, the AI and the UI.

Every action is a frozen value object so it can be logged, replayed and
compared (S-08.2). The engine validates actions against its legal-action
list (durak_engine.api) before applying them.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .cards import Card


@dataclass(frozen=True, slots=True)
class Lead:
    """Opening attack of a turn (T-05.1.1)."""

    card: Card


@dataclass(frozen=True, slots=True)
class Add:
    """Pile-on: add a card whose rank is in play (T-05.2.2)."""

    card: Card


@dataclass(frozen=True, slots=True)
class PassOffer:
    """Decline a pile-on offer (T-05.6.1)."""


@dataclass(frozen=True, slots=True)
class Defend:
    """Beat the attack card at index `target` with `card` (T-06.1/06.2)."""

    card: Card
    target: int


@dataclass(frozen=True, slots=True)
class Take:
    """Take all cards on the table (T-06.5.1)."""


@dataclass(frozen=True, slots=True)
class Transfer:
    """Pass the attack on: discard a same-rank non-trump card (T-07.1.1)."""

    card: Card
    to: int


@dataclass(frozen=True, slots=True)
class TrumpTransfer:
    """Pass the attack on by discarding a trump of the rank in play (T-07.2.1)."""

    card: Card
    to: int


@dataclass(frozen=True, slots=True)
class RevealTransfer:
    """Pass the attack on by revealing a trump of the rank in play (T-07.3.1)."""

    card: Card
    to: int


Action = Lead | Add | PassOffer | Defend | Take | Transfer | TrumpTransfer | RevealTransfer


def action_seat(action: Action, phase_attacker: int, phase_defender: int, offer_seat: int | None) -> int:
    """The seat an action belongs to, given the current phase."""
    if isinstance(action, (Lead,)):
        return phase_attacker
    if isinstance(action, (Add, PassOffer)):
        assert offer_seat is not None
        return offer_seat
    if isinstance(action, Defend):
        return phase_defender
    if isinstance(action, Take):
        return phase_defender
    if isinstance(action, (Transfer, TrumpTransfer, RevealTransfer)):
        return phase_defender
    raise TypeError(f"unknown action {action!r}")  # pragma: no cover


def describe(action: Action) -> str:
    """One-line description used by the move list (T-12.10.1)."""
    if isinstance(action, Lead):
        return f"leads {action.card}"
    if isinstance(action, Add):
        return f"adds {action.card}"
    if isinstance(action, PassOffer):
        return "passes the offer"
    if isinstance(action, Defend):
        return f"defends with {action.card}"
    if isinstance(action, Take):
        return "takes"
    if isinstance(action, Transfer):
        return f"passes on to seat {action.to} (discards {action.card})"
    if isinstance(action, TrumpTransfer):
        return f"passes on to seat {action.to} (discards trump {action.card})"
    if isinstance(action, RevealTransfer):
        return f"passes on to seat {action.to} (reveals trump {action.card})"
    return repr(action)  # pragma: no cover