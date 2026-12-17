"""Shared test setup.

UI tests run with SDL's dummy drivers, so no screen or sound card is needed.
This must be set before pygame creates a window.
"""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
