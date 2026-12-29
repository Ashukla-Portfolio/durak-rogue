"""Command-line simulation runner (S-08.4, T-08.4.3).

Plays full seeded matches with the random-legal driver and reports the
per-step invariants. Runs any game size the engine supports:

    python tools/simulate.py --games 10 --players 2,4,8
    python tools/simulate.py --games 5 --players 6 --seeds 100-104 --json out.json
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from durak_engine.simulate import batch_report  # noqa: E402


def parse_seeds(spec: str) -> list[int]:
    seeds: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-", 1)
            seeds.extend(range(int(lo), int(hi) + 1))
        else:
            seeds.append(int(part))
    return seeds


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--games", type=int, default=10, help="games per player count")
    ap.add_argument("--players", default="2,4,8", help="comma-separated player counts")
    ap.add_argument("--seeds", default=None, help="seed list/ranges (default 0..games-1)")
    ap.add_argument("--json", default=None, help="write the report as JSON here")
    args = ap.parse_args(argv)

    counts = [int(p) for p in args.players.split(",") if p.strip()]
    seeds = parse_seeds(args.seeds) if args.seeds else list(range(args.games))
    all_reports = []
    for n in counts:
        reports = batch_report(seeds, n)
        all_reports.extend(reports)
        for r in reports:
            print(
                f"players={n} seed={r.seed} finished={r.finished} "
                f"turns={r.turns} durak={r.durak} order={r.finishing_order}"
            )
        unfinished = [r.seed for r in reports if not r.finished]
        if unfinished:
            print(f"players={n}: UNFINISHED seeds {unfinished}", file=sys.stderr)
            return 1
    if args.json:
        Path(args.json).write_text(
            json.dumps([asdict(r) for r in all_reports], indent=2), encoding="utf-8"
        )
        print(f"wrote {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())