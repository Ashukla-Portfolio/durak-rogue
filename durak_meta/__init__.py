"""Durak Rogue meta game (T-01.1.1): runs, maps, items, economy, profiles, saves.

The meta game drives whole runs of matches through the engine but never
imports the UI (checked by tests/test_import_boundaries.py).
"""

from .economy import (
    RARITY_PRICES,
    boss_bonus_chips,
    chips_from_cards,
    deny_payout,
    shop_stock,
    victory_offer,
    win_item_choice,
)
from .items import CATALOG, RARITY_POINTS, RARITY_VALUES, Item, register_items

__all__ = [
    "CATALOG",
    "Item",
    "RARITY_POINTS",
    "RARITY_PRICES",
    "RARITY_VALUES",
    "boss_bonus_chips",
    "chips_from_cards",
    "deny_payout",
    "register_items",
    "shop_stock",
    "victory_offer",
    "win_item_choice",
]