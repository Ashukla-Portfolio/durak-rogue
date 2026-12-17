"""AI benchmarks (S-10.1 to S-10.5). Kept out of the test suite on purpose.

Usage:  python tools/benchmark.py [--games 1000] [--seed 0]

Prints one row per check with the durak rate, the target and PASS/FAIL.
Exit code 0 when every check passes. The thresholds are proposals (A-04).
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # run from anywhere

from durak_ai.benchmark import format_results, run_all  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--games", type=int, default=1000, help="games per check")
    parser.add_argument("--seed", type=int, default=0, help="seed of the first game")
    args = parser.parse_args()

    start = time.monotonic()
    results = run_all(args.games, args.seed)
    print(format_results(results))
    print(f"done in {time.monotonic() - start:.1f} s")
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
