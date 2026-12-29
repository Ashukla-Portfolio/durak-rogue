"""Chips, shop, rewards and Deny (F-19, F-37; durak-rogue.md sections 3 and 5).

The economy is pure logic over the engine's outputs: a match earns chips
from the cards each seat beat and took (T-19.3.1, counts from
T-19.3.4); boss fights pay bonus chips from the finishing order
(T-37.2.1); offers, shop stock and Deny payouts pick items from the
catalogue (T-19.2.2, T-19.3.2, T-37.1.2, T-37.2.2). Random choices take
an explicit rng so a run's seeded stream drives them.

Assumptions (the old build's formulas are not on this branch - the
commits the ticket board cites are missing from this repo):
  * the per-card chip rate is 1 chip per card beaten or taken (T-19.3.1);
    it sits against the shop prices of section 5 (3, 5, 8, 12) so a
    first shop item is affordable after about one match;
  * the victory offer weights (T-19.2.2) favour commons over
    legendaries; the shop stock (T-19.3.2) is uniform over distinct
    items.
Revisit both when the workplan artifacts land.
"""

from __future__ import annotations

# -- T-19.3.1: chips from cards beaten and taken --------------------------


def chips_from_cards(beaten: int, taken: int) -> int:
    """Chips a match earns (T-19.3.1): one chip per card beaten and one
    per card taken, from the engine's per-seat counts (T-19.3.4)."""
    return beaten + taken


# -- T-37.1.2: Deny everywhere an item is given or offered ----------------


def deny_payout(offers) -> int:
    """Chips the Deny button pays (section 3, T-37.1.2): the value of the
    best item offered ("Deny: +N chips"); 0 when nothing is offered.

    Deny sits on the choice after a victory, free items, detours' prizes
    and boss rewards; stores are unchanged - no payout there. Every
    offer function below returns the items a Deny button would cover, so
    this one payout rule serves them all.
    """
    return max((item.value for item in offers), default=0)