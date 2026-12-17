"""Card contact sheet for the owner's legibility review (T-12.1.2).

Usage:  python tools/contact_sheet.py [--width 80] [--out contact_sheet.png]

Draws all 52 faces and the card back on one sheet at 100% scale.
"""

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")         # no window needed

import pygame  # noqa: E402

from durak_ui import config  # noqa: E402
from durak_ui.cards_art import CardArt, contact_sheet  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--width", type=int, default=80, help="card width in pixels")
    parser.add_argument("--out", default="contact_sheet.png")
    args = parser.parse_args()
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((1, 1))
    pygame.image.save(contact_sheet(CardArt(config.CARD_IMAGE_FOLDER), args.width), args.out)
    print(f"saved {args.out} (52 faces + back, {args.width} px wide cards)")
    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
