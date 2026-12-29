"""Durak Rogue meta game (T-01.1.1): runs, maps, items, economy, profiles, saves.

The meta game drives whole runs of matches through the engine but never
imports the UI (checked by tests/test_import_boundaries.py).
"""

from .items import CATALOG, RARITY_POINTS, RARITY_VALUES, Item, register_items

__all__ = [
    "CATALOG",
    "Item",
    "RARITY_POINTS",
    "RARITY_VALUES",
    "register_items",
]