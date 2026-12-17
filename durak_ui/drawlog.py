"""Per-frame record of what was drawn (used by automated UI checks).

Every card, card back and key piece of text the renderer draws is logged
with where it went. Tests read the log of the last frame instead of guessing
from pixels: e.g. "no face-up card of another human's hand was drawn".
"""

from dataclasses import dataclass


@dataclass
class DrawEntry:
    kind: str                     # e.g. "hand", "table_attack", "opponent", "revealed", "cap", "button"
    rect: tuple                   # (x, y, w, h)
    card: str | None = None       # card text when drawn face up, None for backs / text
    seat: int | None = None       # whose card / region it is
    text: str | None = None       # for text entries
    mark: str | None = None       # "legal", "selected", "returned", "target" ...


class DrawLog:
    def __init__(self):
        self.entries: list[DrawEntry] = []

    def clear(self) -> None:
        self.entries = []

    def add(self, kind: str, rect, **details) -> None:
        self.entries.append(DrawEntry(kind, tuple(int(v) for v in rect), **details))

    def of(self, kind: str) -> list[DrawEntry]:
        return [e for e in self.entries if e.kind == kind]

    def faces(self) -> list[DrawEntry]:
        """Every face-up card drawn this frame."""
        return [e for e in self.entries if e.card is not None]

    def texts(self) -> list[str]:
        return [e.text for e in self.entries if e.text]
