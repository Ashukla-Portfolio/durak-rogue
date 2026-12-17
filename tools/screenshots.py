"""Table screenshots at 2, 4, 6 and 8 players for review (S-12.2).

Usage:  python tools/screenshots.py [--out screenshots] [--size 1280x720]

Each picture is a real mid-game position (seeded), with you defending against
a pile of attacks, so seats, hand counts, deck, trump card and the table are
all visible.
"""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from durak_ai.agents import HeuristicAgent  # noqa: E402
from durak_ui.app import App  # noqa: E402
from durak_ui.game_screen import GameScreen  # noqa: E402
from durak_ui.seats import SeatConfig  # noqa: E402


def capture(app: App, players: int, path: Path) -> None:
    """Play seeded AI moves until the human seat has to defend with cards on the table."""
    for seed in range(200):
        screen = GameScreen(app, SeatConfig.one_human(players), seed, ai_delay=0.0)
        app.switch(screen)
        agent = HeuristicAgent(seed)
        for _ in range(400):
            app.step([])
            game = screen.game
            if game.over:
                break
            if screen.human_to_act:
                state = game.state
                if state.phase == "defend" and len(state.table) >= 2:
                    app.step([])
                    pygame.image.save(app.screen, str(path))
                    return
                screen.submit(agent.act(game.view(screen.viewer), game.legal()))
    raise RuntimeError(f"no suitable position found for {players} players")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="screenshots")
    parser.add_argument("--size", default="1280x720")
    args = parser.parse_args()
    width, height = (int(v) for v in args.size.split("x"))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    app = App((width, height))
    for players in (2, 4, 6, 8):
        path = out / f"table_{players}_players.png"
        capture(app, players, path)
        print(f"saved {path}")
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
