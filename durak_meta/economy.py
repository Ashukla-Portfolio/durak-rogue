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

from .items import CATALOG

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


# -- T-37.2.1: boss bonus chips --------------------------------------------

# Section 3: 10 for each opponent who finished below you, plus 5 for each
# item that opponent held.
BONUS_PER_BELOW = 10
BONUS_PER_ITEM = 5


def boss_bonus_chips(finishing_order, my_seat, items_held) -> int:
    """Bonus chips for a boss fight (section 3, T-37.2.1).

    finishing_order is the engine's outcome order - seats out first, the
    durak last (T-19.2.1); the opponents who finished below you are the
    seats after you in that order. items_held maps seat -> items held at
    the end of the fight. Surviving and winning both pay this; a win
    additionally offers the item choice (T-37.2.2). Section 5's worked
    examples: a win against the tier-1 duel (1 opponent, 2 items) pays
    20; against a 7-opponent horde carrying 7 items, 105.
    """
    order = list(finishing_order)
    if my_seat not in order:
        raise ValueError("the seat never finished the fight")
    below = order[order.index(my_seat) + 1:]
    return (
        BONUS_PER_BELOW * len(below)
        + BONUS_PER_ITEM * sum(items_held.get(seat, 0) for seat in below)
    )


# -- T-37.2.2: a boss win's item choice -------------------------------------


def win_item_choice(rng, party_items, my_items=(), stacking=False, catalogue=None):
    """The two items a boss win offers (section 3, T-37.2.2).

    One is the party's - picked at random from its items, never one you
    hold unless it stacks - and one is a random Common or Legendary item,
    the rarity decided 50/50. Deny pays the better one's value
    (deny_payout). When no party item is eligible (you hold them all and
    it does not stack), both offers come from the rarity pool, distinct.
    """
    catalogue = CATALOG if catalogue is None else catalogue
    held = {item.id for item in my_items}
    eligible = [item for item in party_items if stacking or item.id not in held]
    rarity = rng.choice(("Common", "Legendary"))  # 50/50 (section 3)
    pool = [item for item in catalogue.values() if item.rarity == rarity]
    random_pick = rng.choice(pool)
    if not eligible:
        others = [item for item in pool if item.id != random_pick.id]
        return random_pick, rng.choice(others)
    return rng.choice(eligible), random_pick


# -- T-19.2.2: weighted item offers of distinct items -----------------------

# First-estimate offer weights (module docstring): commons most common,
# legendaries rarest.
OFFER_WEIGHTS = {"Common": 4, "Uncommon": 3, "Rare": 2, "Legendary": 1}


def _distinct_picks(rng, pool, weights, count):
    """Pick count distinct items from pool, weighted (or uniformly when
    weights is None), without replacement."""
    remaining = list(pool)
    left = list(weights) if weights is not None else None
    picked = []
    for _ in range(min(count, len(remaining))):
        item = rng.choices(remaining, weights=left, k=1)[0]
        picked.append(item)
        index = remaining.index(item)
        remaining.pop(index)
        if left is not None:
            left.pop(index)
    return picked


def victory_offer(rng, count=3, catalogue=None, exclude=()):
    """The post-encounter reward (S-19.2, T-19.2.2): a victory offers
    count distinct items weighted by rarity; the player keeps one for the
    run. Deny pays the best one's value (T-37.1.2). exclude lists items
    (or ids) that must not be offered - the run layer passes what it
    holds when duplicates are not wanted."""
    catalogue = CATALOG if catalogue is None else catalogue
    exclude_ids = {item.id if hasattr(item, "id") else item for item in exclude}
    pool = [item for item in catalogue.values() if item.id not in exclude_ids]
    weights = [OFFER_WEIGHTS[item.rarity] for item in pool]
    return _distinct_picks(rng, pool, weights, count)


# -- T-19.3.2: the shop between encounters ----------------------------------

# Shop prices by rarity (section 5): Deny values (2, 3, 5, 8) are about
# two thirds of these, so buying back what you turned down costs more.
RARITY_PRICES = {"Common": 3, "Uncommon": 5, "Rare": 8, "Legendary": 12}


def shop_stock(rng, count=2, catalogue=None, exclude=()):
    """The shop between encounters (S-19.3, T-19.3.2): count distinct
    items with their prices (section 5: 3, 5, 8, 12). Stores are
    unchanged by Deny - no payout option sits here - and the stock is
    uniform over distinct items (documented assumption; the ticket only
    fixes the count and the prices). Returns (item, price) pairs."""
    catalogue = CATALOG if catalogue is None else catalogue
    exclude_ids = {item.id if hasattr(item, "id") else item for item in exclude}
    pool = [item for item in catalogue.values() if item.id not in exclude_ids]
    picked = _distinct_picks(rng, pool, None, count)
    return [(item, RARITY_PRICES[item.rarity]) for item in picked]