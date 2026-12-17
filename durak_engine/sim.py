"""Random-legal game driver and invariant checks (S-08.4).

Each game is played by random legal choices (seeded, so every run is
repeatable). After every action the driver checks card conservation; at the
end it checks there is exactly one durak; a game that runs past the action
limit is a failure.

Bots, including these random ones, reveal a given card at most twice per
turn (project decision); human players are not limited.
"""

import random
from dataclasses import dataclass, field

from durak_engine import actions as A
from durak_engine.game import Game
from durak_engine.legal import legal_options, random_choice
from durak_engine.state import GameState, conservation_problems

MAX_ACTIONS = 10_000        # harness action limit per game (A-04)
MAX_BOT_REVEALS = 2         # a bot reveals the same card at most twice per turn


def allowed_for_bots(state: GameState, options: list, reveal_counts: dict) -> list:
    """Drop Reveal options a bot has already used twice this turn."""
    return [o for o in options
            if not (isinstance(o, A.Reveal)
                    and reveal_counts.get((state.turn, o.seat, o.card), 0) >= MAX_BOT_REVEALS)]


def random_bot_action(state: GameState, rng: random.Random, reveal_counts: dict):
    """One random legal action, respecting the bot reveal limit."""
    options = allowed_for_bots(state, legal_options(state), reveal_counts)
    action = random_choice(rng.choice(options), rng)
    if isinstance(action, A.Reveal):
        key = (state.turn, action.seat, action.card)
        reveal_counts[key] = reveal_counts.get(key, 0) + 1
    return action


@dataclass
class GameReport:
    players: int
    seed: int
    actions: int = 0
    durak: int | None = None
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def durak_problems(state: GameState) -> list[str]:
    """Exactly one durak: the only seat still holding cards, or the last defender if none do."""
    if state.durak is None:
        return ["game ended without a durak"]
    holders = [s for s in range(state.players) if state.hands[s]]
    if len(holders) > 1:
        return [f"game ended with {len(holders)} players holding cards"]
    if holders and holders[0] != state.durak:
        return [f"durak is seat {state.durak} but seat {holders[0]} holds the cards"]
    return []


def run_random_game(players: int, seed: int, max_actions: int = MAX_ACTIONS,
                    check_every_step: bool = True, tamper=None) -> GameReport:
    """Play one seeded random game. `tamper(step, state)` is a testing hook that may
    corrupt the state after a step, to prove the invariant checks catch it."""
    game, rng, reveal_counts = Game(players, seed), random.Random(seed), {}
    report = GameReport(players, seed)
    while not game.over:
        if len(game.log) >= max_actions:
            report.problems.append(f"action limit of {max_actions} reached")
            break
        game.play(random_bot_action(game.state, rng, reveal_counts))
        step = len(game.log)
        if tamper:
            tamper(step, game.state)
        if check_every_step:
            missing = conservation_problems(game.state)
            if missing:
                report.problems.append(f"step {step}: cards not conserved: {', '.join(missing)}")
                break
    report.actions, report.durak = len(game.log), game.durak
    if game.over and not report.problems:
        report.problems += durak_problems(game.state)
    return report


def run_batch(player_counts=(2, 4, 8), games: int = 10, first_seed: int = 0) -> dict[int, list[GameReport]]:
    """`games` seeded games for each player count."""
    return {n: [run_random_game(n, first_seed + i) for i in range(games)] for n in player_counts}


def format_report(batch: dict[int, list[GameReport]]) -> str:
    lines = ["players  games  failures  avg actions"]
    for n, reports in batch.items():
        failures = sum(not r.ok for r in reports)
        average = sum(r.actions for r in reports) / len(reports)
        lines.append(f"{n:>7}  {len(reports):>5}  {failures:>8}  {average:>11.0f}")
        lines += [f"    seed {r.seed}: {p}" for r in reports for p in r.problems]
    return "\n".join(lines)
