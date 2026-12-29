"""Event log and replay (S-08.2).

The event log is append-only (T-08.2.1): every action, draw, discard,
transfer, reveal, hook effect and phase change is recorded with a
sequence number. Replay (T-08.2.2) rebuilds a match from its seed and
its applied actions; the state hash of the replay must equal the hash of
the original.
"""

from __future__ import annotations

import hashlib
import json

from .state import GameState


def state_hash(state: GameState) -> str:
    """Canonical hash of everything that defines the position."""
    payload = {
        "hands": [[str(c) for c in h] for h in state.hands],
        "deck": [str(c) for c in state.deck],
        "discard": [str(c) for c in state.discard],
        "pairs": [
            [str(p.attack.card), p.attack.seat,
             str(p.defence) if p.defence is not None else None, p.defender]
            for p in state.pairs
        ],
        "trump_suit": None if state.trump_suit is None else int(state.trump_suit),
        "trump_card": None if state.trump_card is None else str(state.trump_card),
        "attacker": state.attacker,
        "lead_attacker": state.lead_attacker,
        "defender": state.defender,
        "phase": state.phase,
        "cap": state.cap,
        "ranks": sorted(state.ranks_in_play),
        "revealed": [[str(c), s] for c, s in state.revealed],
        "knowledge": [{str(c): o for c, o in k.items()} for k in state.knowledge],
        "attack_order": [[s, str(c)] for s, c in state.attack_order],
        "defended_count": state.defended_count,
        "has_defended": state.has_defended,
        "turn_number": state.turn_number,
        "out_order": list(state.out_order),
        "deck_was_empty": state.deck_was_empty,
        "finished": state.finished,
        "durak": state.durak,
        "finishing_order": list(state.finishing_order),
    }
    blob = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def replay(seed: int, n_players: int, actions, bus=None):
    """Rebuild a match from its seed and the actions applied to it
    (T-08.2.2). `bus` is a fresh HookBus for the replay when the match
    was played with items."""
    from .game import Game

    game = Game(seed, n_players, bus)
    for action in actions:
        game.apply(action)
    return game