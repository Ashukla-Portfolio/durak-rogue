#!/usr/bin/env python3
"""AI benchmark CLI (T-10.1.2, S-10.5, T-32.1.2).

    python tools/ai_benchmark.py --games 1000 --players 2,4,8 --workers 8
    python tools/ai_benchmark.py --games 4000 --players 2 --knowing --json knowing.json

Reports the durak rate per seat, the finish rate and the average turn
count for each player count. `--knowing` gives seat 0 Open Book knowledge
(the T-32.1.2 measurement: the AI plays with what it sees); run it with
and without and compare seat 0's durak rate.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from durak_ai.benchmark import format_gates, run_benchmark, run_gates  # noqa: E402


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--games", type=int, default=1000, help="games per player count")
    p.add_argument("--players", default="2,4,8", help="comma-separated player counts")
    p.add_argument("--seat0", choices=["heuristic", "random"], default="heuristic",
                   help="seat 0's agent")
    p.add_argument("--opponents", choices=["heuristic", "random"], default="random",
                   help="the other seats' agent")
    p.add_argument("--knowing", action="store_true",
                   help="seat 0 gets Open Book knowledge (T-32.1.2)")
    p.add_argument("--gates", action="store_true",
                   help="run the full gate suite (T-10.1.2, S-10.2..S-10.5) "
                        "instead of the seat-0 report")
    p.add_argument("--workers", type=int, default=1, help="parallel processes")
    p.add_argument("--seed", type=int, default=0, help="first game seed")
    p.add_argument("--json", metavar="PATH", help="write the results as JSON")
    args = p.parse_args()

    if args.gates:
        results = run_gates(games=args.games, seed_start=args.seed, workers=args.workers)
        print(format_gates(results))
        if args.json:
            path = pathlib.Path(args.json)
            path.write_text(json.dumps([r.as_dict() for r in results], indent=2) + "\n")
            print(f"wrote {path}")
        return

    out: dict = {}
    for players in [int(x) for x in args.players.split(",")]:
        r = run_benchmark(
            seat0=args.seat0,
            opponents=args.opponents,
            n_players=players,
            games=args.games,
            seed_start=args.seed,
            workers=args.workers,
            knowing=args.knowing,
        )
        out[str(players)] = r.as_dict()
        rates = ", ".join(f"{x:.3f}" for x in r.durak_rate)
        print(
            f"players={players} games={r.games} finished={r.finished} "
            f"stalemates={r.stalemates} no_durak={r.no_durak} "
            f"seat0={'heuristic' if args.seat0 == 'heuristic' else 'random'} "
            f"knowing={args.knowing} durak_rates=[{rates}] "
            f"avg_turns={r.avg_turns:.1f}"
        )
    if args.json:
        path = pathlib.Path(args.json)
        path.write_text(json.dumps(out, indent=2) + "\n")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()