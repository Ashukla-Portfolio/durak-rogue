"""Durak Rogue entry point (T-01.1.3, routed by E-04 / S-15.3).

Opens the game window and runs the screen flow (main menu -> quick play ->
game table). --seconds closes the window after that many seconds (0 = stay
open); tests/test_epic_end.py uses it for the real-time epic-end check.
"""

from __future__ import annotations

import argparse
import sys


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Durak Rogue")
    parser.add_argument(
        "--seconds",
        type=float,
        default=0.0,
        help="close the window after this many seconds (0 = stay open)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    from durak_ui.app import run  # imported here so the engine packages stay pygame-free

    return run(quit_after=args.seconds or None)


if __name__ == "__main__":
    sys.exit(main())