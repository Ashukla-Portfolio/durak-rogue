"""Durak Rogue entry point (T-01.1.3).

Minimal: opens a window and runs the event loop until it is closed or the
--seconds budget (used by the epic-end check, tests/test_epic_end.py) runs
out. Later epics route this into the real screen flow (F-15, S-15.3).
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
    import pygame  # imported here so the engine packages stay pygame-free

    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    pygame.display.set_caption("Durak Rogue")
    clock = pygame.time.Clock()
    running = True
    elapsed = 0.0
    while running:
        dt_ms = clock.tick(60)
        elapsed += dt_ms / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        screen.fill((24, 68, 42))  # table green
        pygame.display.flip()
        if args.seconds and elapsed >= args.seconds:
            running = False
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())