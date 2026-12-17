"""Full-game random simulation gate (S-08.4).

Usage:  python tools/simulate.py [--games 10] [--players 2 4 8] [--seed 0]

Default: 10 seeded games for each of 2, 4 and 8 players (project decision).
Exit code 0 when every game passes its invariants, 1 otherwise.
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # run from anywhere

from durak_engine.sim import format_report, run_batch  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--games", type=int, default=10, help="games per player count")
    parser.add_argument("--players", type=int, nargs="+", default=[2, 4, 8])
    parser.add_argument("--seed", type=int, default=0, help="seed of the first game")
    args = parser.parse_args()

    start = time.monotonic()
    batch = run_batch(tuple(args.players), args.games, args.seed)
    print(format_report(batch))
    print(f"done in {time.monotonic() - start:.1f} s")
    return 0 if all(r.ok for reports in batch.values() for r in reports) else 1


if __name__ == "__main__":
    sys.exit(main())
