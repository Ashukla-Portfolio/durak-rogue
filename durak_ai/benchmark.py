"""AI benchmark harness (T-10.1.2, S-10.2 to S-10.5).

Runs many seeded games and reports how often a seat ends up durak. The agent
under test sits at a different seat each game (game number mod players) so
seat order cannot bias the result. Not part of the test suite; run with
`python tools/benchmark.py` (1,000 games per check by default).
"""

from dataclasses import dataclass

from durak_engine import actions as A
from durak_ai.agents import HeuristicAgent, RandomAgent
from durak_ai.match import play_match


@dataclass
class BenchResult:
    check: str
    players: int
    games: int
    durak_rate: float
    target: str
    passed: bool
    transfers: int = 0
    reveals: int = 0


def random_seat_rates(players: int, games: int, first_seed: int = 0) -> list[float]:
    """Durak rate of each seat when every seat is a RandomAgent."""
    counts = [0] * players
    for g in range(games):
        seed = first_seed + g
        game = play_match(players, seed, [RandomAgent(seed * 10 + s) for s in range(players)])
        counts[game.durak] += 1
    return [c / games for c in counts]


def test_agent_rate(players: int, games: int, make_agent, first_seed: int = 0):
    """Durak rate of one test agent against random agents, plus its transfer/reveal counts."""
    durak = transfers = reveals = 0
    for g in range(games):
        seed = first_seed + g
        seat = g % players
        agents = [RandomAgent(seed * 10 + s) for s in range(players)]
        agents[seat] = make_agent(seed)
        game = play_match(players, seed, agents)
        durak += game.durak == seat
        transfers += sum(isinstance(a, A.Transfer) and a.seat == seat for a in game.log)
        reveals += sum(isinstance(a, A.Reveal) and a.seat == seat for a in game.log)
    return durak / games, transfers, reveals


test_agent_rate.__test__ = False        # not a pytest test despite the name


def run_all(games: int = 1000, first_seed: int = 0) -> list[BenchResult]:
    results = []

    rates = random_seat_rates(4, games, first_seed)
    seats = ", ".join(f"{r:.1%}" for r in rates)
    results.append(BenchResult(f"T-10.1.2 four random agents (max of {seats})", 4, games, max(rates),
                               "every seat 20%-30%", all(0.20 <= r <= 0.30 for r in rates)))

    ablations = (("S-10.2 defence heuristic only", dict(attack=False, transfer=False), 0.20, "<20%"),
                 ("S-10.3 attack heuristic only", dict(defence=False, transfer=False), 0.20, "<20%"),
                 ("S-10.4 transfer heuristic only", dict(defence=False, attack=False), 0.25, "<=25%, >=1 transfer"))
    for name, flags, limit, target in ablations:
        rate, transfers, reveals = test_agent_rate(4, games, lambda s, f=flags: HeuristicAgent(s, **f), first_seed)
        ok = rate <= limit if "S-10.4" in name else rate < limit
        if "S-10.4" in name:
            ok = ok and transfers >= 1
        results.append(BenchResult(name, 4, games, rate, target, ok, transfers, reveals))

    for n in (2, 4, 8):
        limit = 0.6 / n
        rate, transfers, reveals = test_agent_rate(n, games, lambda s: HeuristicAgent(s), first_seed)
        results.append(BenchResult(f"S-10.5 full heuristic, {n} players", n, games, rate,
                                   f"<{limit:.1%} (60% of 1/{n})", rate < limit, transfers, reveals))
    return results


def format_results(results: list[BenchResult]) -> str:
    lines = [f"{'check':<58} {'games':>5} {'durak':>7}  {'target':<22} {'result':<6} transfers reveals"]
    for r in results:
        lines.append(f"{r.check:<58} {r.games:>5} {r.durak_rate:>7.1%}  {r.target:<22} "
                     f"{'PASS' if r.passed else 'FAIL':<6} {r.transfers:>9} {r.reveals:>7}")
    return "\n".join(lines)
