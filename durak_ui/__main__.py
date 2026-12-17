"""Entry point: python -m durak_ui [--quit-after SECONDS]"""

import argparse
import sys

from durak_ui.app import run


def main() -> int:
    parser = argparse.ArgumentParser(prog="durak_ui", description="Play durak-rogue.")
    parser.add_argument("--quit-after", type=float, default=None,
                        help="testing aid: close the window after this many seconds")
    args = parser.parse_args()
    return run(quit_after=args.quit_after)


if __name__ == "__main__":
    sys.exit(main())
