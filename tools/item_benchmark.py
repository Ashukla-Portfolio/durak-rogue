#!/usr/bin/env python3
"""Item power benchmark (F-36, S-36.1, T-36.1.1).

Every catalogue item is measured the same way: seeded games with the
item held by seat 0 (the heuristic AI, which plays with the knowledge it
is shown) against a random field, at 2 and 4 players. The report gives
seat 0's durak rate per item and the delta against the no-item baseline
(positive delta = the item helps); every figure is written as JSON for
the band calibration (T-36.1.2, Solgareth's results).

    python tools/item_benchmark.py --games 200 --players 2,4 --workers 12 --json items.json
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from durak_ai.benchmark import run_benchmark  # noqa: E402
from durak_engine.hooks import HookBus  # noqa: E402
from durak_meta.items import CATALOG, register_items  # noqa: E402


class ItemBus:
    """bus_factory for run_benchmark: registers one item for seat 0.

    A class rather than a closure so the process pool can pickle it;
    durak_ai itself never imports durak_meta (import boundary) - the
    wiring lives here, in the tool."""

    def __init__(self, item_id: str):
        self.item_id = item_id

    def __call__(self, seed: int) -> HookBus:
        bus = HookBus()
        register_items(bus, {0: [self.item_id]})
        return bus


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--games", type=int, default=200,
                   help="games per item per player count")
    p.add_argument("--players", default="2,4", help="comma-separated player counts")
    p.add_argument("--workers", type=int, default=1, help="parallel processes")
    p.add_argument("--seed", type=int, default=0, help="first game seed")
    p.add_argument("--json", metavar="PATH", help="write every figure as JSON")
    args = p.parse_args()

    player_counts = [int(x) for x in args.players.split(",")]
    out: dict = {"games": args.games, "seed_start": args.seed, "baseline": {}}

    for players in player_counts:
        base = run_benchmark(n_players=players, games=args.games,
                             seed_start=args.seed, workers=args.workers)
        out["baseline"][str(players)] = base.as_dict()
        rates = ", ".join(f"{x:.3f}" for x in base.durak_rate)
        print(f"baseline players={players}: seat0 durak {base.durak_rate[0]:.3f} "
              f"(all seats [{rates}]), finished={base.finished}, "
              f"stalemates={base.stalemates}", flush=True)

    out["items"] = {}
    for item_id in sorted(CATALOG):
        item = CATALOG[item_id]
        out["items"][item_id] = {
            "name": item.name,
            "rarity": item.rarity,
            "mechanics": list(item.mechanics),
            "players": {},
        }
        for players in player_counts:
            r = run_benchmark(n_players=players, games=args.games,
                              seed_start=args.seed, workers=args.workers,
                              bus_factory=ItemBus(item_id))
            base_rate = out["baseline"][str(players)]["durak_rate"][0]
            rate = r.durak_rate[0]
            out["items"][item_id]["players"][str(players)] = {
                "seat0_durak_rate": round(rate, 4),
                "baseline_rate": base_rate,
                "delta": round(base_rate - rate, 4),
                "finished": r.finished,
                "stalemates": r.stalemates,
            }
            print(f"{item_id:<16} players={players}: seat0 durak {rate:.3f} "
                  f"vs baseline {base_rate:.3f} (delta {base_rate - rate:+.3f}), "
                  f"finished={r.finished}, stalemates={r.stalemates}", flush=True)

    if args.json:
        path = pathlib.Path(args.json)
        path.write_text(json.dumps(out, indent=2) + "\n")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()