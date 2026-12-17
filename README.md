# durak-rogue

A roguelite built on the card game durak, made with pygame-ce.

## Layout

| Path | What lives there |
|---|---|
| `durak_engine/` | Rules engine. Pure Python; must never import pygame. |
| `durak_ui/` | pygame front end: window, rendering, input. |
| `tests/` | Automated tests (pytest). |
| `conftest.py` | Lets pytest import both packages from the repo root. |

Install, run and test commands are added with pinned versions in T-01.1.2.
