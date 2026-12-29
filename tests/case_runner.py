"""Declarative rule-case runner (T-02.1.2, S-02.1).

Case files live in tests/cases/*.json (schema in tests/README.md). Each
case has a "kind" that selects a checker registered here. Checkers grow
with the engine; a new rule case is a new JSON file, no Python needed.
"""

from __future__ import annotations

import json
import pathlib
from typing import Callable

ROOT = pathlib.Path(__file__).resolve().parent.parent

CHECKS: dict[str, Callable[[dict], None]] = {}


def check(kind: str) -> Callable[[Callable[[dict], None]], Callable[[dict], None]]:
    """Register a checker for a case kind."""

    def deco(fn: Callable[[dict], None]) -> Callable[[dict], None]:
        CHECKS[kind] = fn
        return fn

    return deco


@check("layout")
def _check_layout(case: dict) -> None:
    for rel in case["expect"]:
        assert (ROOT / rel).is_dir(), f"missing {rel}"


@check("deck")
def _check_deck(case: dict) -> None:
    from durak_engine import deck as deck_mod

    cards = deck_mod.build_deck(case["players"])
    assert len(cards) == case["expect_count"], (
        f"deck for {case['players']} players: {len(cards)} != {case['expect_count']}"
    )
    assert len(set(cards)) == len(cards), "deck has duplicate cards"
    shuffled = deck_mod.seeded_shuffle(cards, case.get("seed", 0))
    assert sorted(shuffled, key=str) == sorted(cards, key=str), (
        "shuffle lost or duplicated cards"
    )


@check("deal")
def _check_deal(case: dict) -> None:
    """Initial deal invariants (T-03.2.1, T-03.3.1, T-03.4.1, S-03.4)."""
    from durak_engine.events import state_hash
    from durak_engine.game import Game
    from durak_engine.state import check_conservation

    players = case["players"]
    seed = case["seed"]
    game = Game(seed, players)
    st = game.state
    # Everyone holds the agreed hand size and the match is ready to lead.
    assert all(len(h) == 6 for h in st.hands), "hands are not 6 cards"
    assert st.phase == "lead"
    assert 0 <= st.attacker < players
    assert st.defender == (st.attacker + 1) % players, "defender is not the next seat"
    assert st.trump_suit is not None, "no trump suit designated"
    # The trump indicator sits at the deck bottom, or a player drew it.
    in_hand = any(st.trump_card in h for h in st.hands)
    assert (st.deck and st.deck[-1] is st.trump_card) or in_hand or st.trump_card is None
    check_conservation(st)
    # Determinism: the same seed deals the same match (T-03.1.3).
    again = Game(seed, players)
    assert state_hash(game.state) == state_hash(again.state), "same seed, different deal"
    other = Game(seed + 1, players)
    assert state_hash(game.state) != state_hash(other.state), "seeds collide"


def load_case_files(directory: pathlib.Path | None = None) -> list[tuple[pathlib.Path, dict]]:
    directory = directory or ROOT / "tests" / "cases"
    out: list[tuple[pathlib.Path, dict]] = []
    for path in sorted(directory.glob("*.json")):
        out.append((path, json.loads(path.read_text(encoding="utf-8"))))
    return out


def run_case(case: dict) -> None:
    kind = case.get("kind")
    fn = CHECKS.get(kind)
    assert fn is not None, f"unknown case kind {kind!r}"
    fn(case)