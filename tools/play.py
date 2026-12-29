#!/usr/bin/env python3
"""Terminal play harness - a stopgap so the work is playable now (E-04's
pygame UI is the real front end).

You sit at one seat; the others are the AI (heuristic by default). The
board, your hand and a numbered menu of the engine's legal actions are
printed each time it is your decision; pick by number. When the match
ends the harness reports the engine's outcome - finishing order, places,
victory and the durak (T-19.2.1) - plus the chips your beaten/taken cards
earned (T-19.3.1 over T-19.3.4).

    python tools/play.py                       # you at seat 0 vs the heuristic AI
    python tools/play.py --players 4 --ai random
    python tools/play.py --watch --seed 7      # watch two AIs play, no input

This is a dev tool, not a ticketed deliverable: it drives the same
Game / view_for / agents the benchmarks use, and validates every action
through the engine (Game.apply raises on an illegal one).
"""

from __future__ import annotations

import argparse
import pathlib
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from durak_ai.agents import HeuristicAgent, RandomAgent  # noqa: E402
from durak_ai.match import REPEAT_LIMIT, action_key, config_key  # noqa: E402
from durak_engine.actions import Defend, describe  # noqa: E402
from durak_engine.cards import SUIT_UNICODE  # noqa: E402
from durak_engine.defence import pairing_table  # noqa: E402
from durak_engine.game import Game  # noqa: E402
from durak_engine.views import view_for  # noqa: E402
from durak_meta.economy import chips_from_cards  # noqa: E402

ACTION_LIMIT = 20000  # same ceiling the Match runner uses (T-08.4.2)

HELP = """\
Pick the number next to the move you want. The engine lists only legal
actions, so a numbered choice is always playable.
  lead/add   - play a card (opening attack, or pile onto the table)
  defend     - beat one attack on the table with a card
  take       - pick up every card on the table
  pass       - decline a pile-on offer
  pass on    - transfer the attack (discard a same-rank card / trump)
h = this help, q = quit."""


def label(action, view) -> str:
    """A menu line for one legal action; Defend names its target attack."""
    if isinstance(action, Defend):
        attack = view.pairs[action.target][0]
        return f"defend attack #{action.target} ({attack}) with {action.card}"
    return describe(action)


def render(game: Game, focus_seat: int | None) -> None:
    """The public board, plus focus_seat's hand when given."""
    st = game.state
    trump = st.trump_suit
    trump_txt = f"{SUIT_UNICODE[trump]} {trump.name}" if trump is not None else "?"
    print(f"Trump: {trump_txt}   Deck: {len(st.deck)}   Discard: {len(st.discard)}")
    print(
        f"Phase: {st.phase}   attacker: seat {st.attacker}   "
        f"lead: seat {st.lead_attacker}   defender: seat {st.defender}   cap: {st.cap}"
    )
    print("Hands: " + "   ".join(f"seat {s}: {len(h)}" for s, h in enumerate(st.hands)))
    pairs = pairing_table(st)
    if pairs:
        print("Table:")
        for i, (attack, a_seat, defence, d_seat) in enumerate(pairs):
            if defence is not None:
                print(f"  #{i}: {attack} (attack, seat {a_seat})  beat by {defence} (seat {d_seat})")
            else:
                print(f"  #{i}: {attack} (attack, seat {a_seat})  UNDEFENDED")
    else:
        print("Table: (empty)")
    if st.revealed:
        print("Revealed trumps: " + ", ".join(str(card) for card, _ in st.revealed))
    if focus_seat is not None:
        hand = view_for(game, focus_seat).hand
        hand = sorted(hand, key=lambda c: (c.is_trump(trump), c.plain_sort_key))
        print(f"Seat {focus_seat}'s hand: " + " ".join(card.label for card in hand))


def prompt_human(legal, view):
    """Numbered menu; returns the chosen action, or None to quit."""
    while True:
        print("Your move - pick a number (h = help, q = quit):")
        for i, action in enumerate(legal, 1):
            print(f"  {i}) {label(action, view)}")
        try:
            line = input("> ").strip().lower()
        except EOFError:
            print("\n(no input - quitting)")
            return None
        if line in ("q", "quit"):
            return None
        if line in ("h", "help"):
            print(HELP)
            continue
        if line.isdigit() and 1 <= int(line) <= len(legal):
            return legal[int(line) - 1]
        print("Not a legal choice - try again.")


def render_final(game: Game, human_seat: int, watch: bool = False) -> None:
    outcome = game.outcome
    st = game.state
    print("\n=== Game over ===")
    if watch:
        shown, who = 0, "Seat 0 (viewpoint)"
    else:
        place = outcome.place(human_seat)
        if outcome.winner == human_seat:
            print("You win - you went out first!")
        elif outcome.durak == human_seat:
            print("You are the durak - you lose this match.")
        else:
            print(f"You survive in place {place}.")
        shown, who = human_seat, "Your"
    print(f"Winner (first out): seat {outcome.winner}    Durak: seat {outcome.durak}")
    print("Finishing order: " + ", ".join(f"seat {s}" for s in outcome.finishing_order))
    beaten, taken = st.beaten[shown], st.taken[shown]
    print(
        f"{who} cards: beaten {beaten}, taken {taken}  ->  "
        f"chips earned: {chips_from_cards(beaten, taken)}"
    )


def play(seed, n_players, human_seat, ai_name, ai_seed, watch):
    game = Game(seed, n_players)
    agent = HeuristicAgent(ai_seed) if ai_name == "heuristic" else RandomAgent(ai_seed)
    focus = 0 if watch else human_seat
    visits: Counter = Counter()
    choices: dict = defaultdict(Counter)
    step = 0
    while not game.state.finished:
        seat = game.decision_seat()
        if seat is None:
            break
        view = view_for(game, seat)
        legal = view.legal
        if not legal:
            print("No legal actions - stopping.")
            return
        is_human = (not watch) and seat == human_seat
        if watch or is_human:
            render(game, focus)
        if is_human:
            action = prompt_human(legal, view)
            if action is None:
                print("Quitted - match abandoned.")
                return
        else:
            action = agent.act(view, legal)
        # Stall detector (T-09.3.2): force variety on AI seats only, so a
        # repeated position breaks while human agency stays untouched.
        key = config_key(game.state)
        visits[key] += 1
        if visits[key] > REPEAT_LIMIT and not is_human:
            used = choices[key]
            action = min(legal, key=lambda a: (used.get(action_key(a), 0), repr(a)))
        choices[key][action_key(action)] += 1
        game.apply(action)
        step += 1
        print(f"  -> seat {seat}: {describe(action)}")
        if step > ACTION_LIMIT:
            print("Action limit reached (a stalemate deal) - stopping.")
            return
    render_final(game, human_seat, watch)


def main() -> None:
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--players", type=int, default=2)
    p.add_argument("--seat", type=int, default=0, help="your seat")
    p.add_argument("--ai", choices=("heuristic", "random"), default="heuristic")
    p.add_argument("--ai-seed", type=int, default=None, help="defaults to seed + 1")
    p.add_argument("--watch", action="store_true", help="all seats AI, no input")
    args = p.parse_args()
    if not 2 <= args.players <= 8:
        p.error("--players must be 2..8")
    if not 0 <= args.seat < args.players:
        p.error("--seat must be 0..players-1")
    ai_seed = args.ai_seed if args.ai_seed is not None else args.seed + 1
    play(args.seed, args.players, args.seat, args.ai, ai_seed, args.watch)


if __name__ == "__main__":
    main()