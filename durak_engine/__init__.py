"""durak_engine: the durak rules engine.

This package holds the game rules only: cards, decks, the deal, turns,
validation and game end. It must stay independent of pygame so it can be
tested and simulated without a window.

Boundary rule (G-2): never import pygame anywhere under this package.
"""
