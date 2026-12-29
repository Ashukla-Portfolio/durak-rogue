"""Benchmark harness (T-10.1.2, S-10.5, T-32.1.2).

Runs seeded matches with a seat configuration and reports the durak rate
per seat, the finish rate and the average turn count.

Configurations:
  seat0="heuristic", opponents="random"  - the S-10.5 composite gate:
      how often the heuristic seat is the durak against a random field;
  seat0="random", opponents="random"     - the random baseline (S-10.1);
  seat0/opponents="heuristic"            - all-heuristic matches.

`knowing=True` seeds Open Book knowledge for seat 0 at match start (the
whole hand of every other seat) - the measurement behind T-32.1.2 (the
AI plays with what it sees). With `knowing=False` and no items the AI
knows nothing extra, so the two runs differ only by the known-card
layer (F-32).
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field

from durak_ai.agents import HeuristicAgent, RandomAgent
from durak_ai.match import AIController, Match, StalemateError
from durak_engine.actions import RevealTransfer, Transfer, TrumpTransfer
from durak_engine.hooks import HookBus


def open_book_bus() -> HookBus:
    """A bus that shows seat 0 every other seat's whole hand at match
    start (Open Book, F-35; the T-32.1.2 measurement)."""
    bus = HookBus()

    def handler(ctx, **kw):
        for seat in range(1, ctx.state.n_players):
            ctx.show_hand(0, seat)

    bus.register("match_start", handler)
    return bus


@dataclass
class BenchResult:
    n_players: int
    games: int
    finished: int
    durak_counts: list[int] = field(default_factory=list)
    turns_total: int = 0
    stalemates: int = 0
    no_durak: int = 0
    knowing: bool = False
    seat0: str = "heuristic"
    opponents: str = "random"

    @property
    def durak_rate(self) -> list[float]:
        n = max(1, self.finished)
        return [c / n for c in self.durak_counts]

    @property
    def avg_turns(self) -> float:
        return self.turns_total / max(1, self.games)

    def as_dict(self) -> dict:
        return {
            "n_players": self.n_players,
            "games": self.games,
            "finished": self.finished,
            "stalemates": self.stalemates,
            "no_durak": self.no_durak,
            "durak_counts": list(self.durak_counts),
            "durak_rate": [round(r, 4) for r in self.durak_rate],
            "avg_turns": round(self.avg_turns, 2),
            "knowing": self.knowing,
            "seat0": self.seat0,
            "opponents": self.opponents,
        }


def _play_one(job) -> dict:
    seed, n_players, seat0_kind, other_kind, knowing, bus_factory = job
    agents = []
    for seat in range(n_players):
        s = seed * 31 + seat * 7 + 1
        kind = seat0_kind if seat == 0 else other_kind
        if kind == "heuristic":
            agents.append(HeuristicAgent(seed=s))
        else:
            agents.append(RandomAgent(seed=s))
    controllers = [AIController(a) for a in agents]
    bus = open_book_bus() if knowing else None
    if bus_factory is not None:
        bus = bus_factory(seed)
    try:
        game = Match(seed, n_players, controllers, bus=bus).run()
    except StalemateError:
        # A provably unfinishable deal (S-08.4 class): counted, not crashed.
        return {"seed": seed, "finished": False, "stalemate": True, "durak": None, "turns": 0}
    st = game.state
    return {
        "seed": seed,
        "finished": st.finished,
        "stalemate": False,
        "durak": st.durak,
        "turns": st.turn_number,
    }


def run_benchmark(
    seat0: str = "heuristic",
    opponents: str = "random",
    n_players: int = 2,
    games: int = 100,
    seed_start: int = 0,
    workers: int = 1,
    knowing: bool = False,
    bus_factory=None,
) -> BenchResult:
    """Run `games` seeded matches and aggregate the durak rates.

    `bus_factory(seed) -> HookBus` attaches a custom bus (items, T-36.1.1)
    instead of the Open Book knowledge; the caller owns the wiring so
    durak_ai never imports the meta game (import boundary)."""
    jobs = [
        (seed_start + i, n_players, seat0, opponents, knowing, bus_factory)
        for i in range(games)
    ]
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(_play_one, jobs, chunksize=4))
    else:
        results = [_play_one(j) for j in jobs]
    durak_counts = [0] * n_players
    finished = 0
    turns = 0
    stalemates = 0
    no_durak = 0
    for r in results:
        turns += r["turns"]
        if r.get("stalemate"):
            stalemates += 1
        if r["finished"]:
            finished += 1
            if r["durak"] is not None:
                durak_counts[r["durak"]] += 1
            else:
                # Clean finish: deck gone with every card discarded, no
                # holder left - a legitimate ending without a durak.
                no_durak += 1
    return BenchResult(
        n_players=n_players,
        games=games,
        finished=finished,
        durak_counts=durak_counts,
        turns_total=turns,
        stalemates=stalemates,
        no_durak=no_durak,
        knowing=knowing,
        seat0=seat0,
        opponents=opponents,
    )


# ---------------------------------------------------------------------------
# Gate suite (T-10.1.2, S-10.2 to S-10.5): the agent under test rotates
# through the seats (game number mod players) so seat order cannot bias
# the result; the field is random. Rates are over finished games; the
# rare unfinishable deals (S-08.4 class) are counted, not diluted.
# ---------------------------------------------------------------------------


@dataclass
class GateResult:
    check: str
    players: int
    games: int
    finished: int
    stalemates: int
    durak_rate: float
    target: str
    passed: bool
    transfers: int = 0
    reveals: int = 0

    def as_dict(self) -> dict:
        return {
            "check": self.check,
            "players": self.players,
            "games": self.games,
            "finished": self.finished,
            "stalemates": self.stalemates,
            "durak_rate": round(self.durak_rate, 4),
            "target": self.target,
            "passed": self.passed,
            "transfers": self.transfers,
            "reveals": self.reveals,
        }


def _rate_job(job) -> dict:
    """One rotating-seat game: the test agent (heuristic with `flags`, or
    random) at seat `seat`, random field otherwise."""
    seed, players, seat, kind, flags = job
    agents = []
    for s in range(players):
        agent_seed = seed * 10 + s + 1
        if s == seat and kind == "heuristic":
            agents.append(HeuristicAgent(agent_seed, **flags))
        else:
            agents.append(RandomAgent(agent_seed))
    controllers = [AIController(a) for a in agents]
    try:
        match = Match(seed, players, controllers)
        match.run()
    except StalemateError:
        return {"finished": False, "stalemate": True, "durak_for_test": False,
                "transfers": 0, "reveals": 0}
    st = match.game.state
    transfers = sum(
        1 for s, a in match.history
        if s == seat and isinstance(a, (Transfer, TrumpTransfer))
    )
    reveals = sum(
        1 for s, a in match.history
        if s == seat and isinstance(a, RevealTransfer)
    )
    return {
        "finished": st.finished,
        "stalemate": False,
        "durak_for_test": st.durak == seat,
        "transfers": transfers,
        "reveals": reveals,
    }


def _random_seat_job(job) -> dict:
    """One all-random game; returns the durak seat (or None)."""
    seed, players = job
    agents = [RandomAgent(seed * 10 + s + 1) for s in range(players)]
    controllers = [AIController(a) for a in agents]
    try:
        match = Match(seed, players, controllers)
        match.run()
    except StalemateError:
        return {"finished": False, "stalemate": True, "durak": None}
    st = match.game.state
    return {"finished": st.finished, "stalemate": False, "durak": st.durak}


def _run_jobs(fn, jobs, workers):
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            return list(ex.map(fn, jobs, chunksize=4))
    return [fn(j) for j in jobs]


def seat_rates(players: int, games: int, seed_start: int = 0, workers: int = 1) -> list[float]:
    """Durak rate of each seat when every seat is random (T-10.1.2
    sanity: the field must be fair, ~1/n per seat)."""
    jobs = [(seed_start + g, players) for g in range(games)]
    results = _run_jobs(_random_seat_job, jobs, workers)
    counts = [0] * players
    for r in results:
        if r["finished"] and r["durak"] is not None:
            counts[r["durak"]] += 1
    finished = sum(1 for r in results if r["finished"])
    n = max(1, finished)
    return [c / n for c in counts]


def agent_rate(
    players: int,
    games: int,
    flags: dict | None = None,
    seed_start: int = 0,
    workers: int = 1,
) -> tuple[float, int, int, int, int]:
    """Rotating-seat durak rate of the heuristic agent (with `flags`)
    against a random field, plus its transfer/reveal counts and the
    stalemate count. Returns (rate, transfers, reveals, stalemates,
    finished)."""
    flags = flags or {}
    jobs = [
        (seed_start + g, players, g % players, "heuristic", flags)
        for g in range(games)
    ]
    results = _run_jobs(_rate_job, jobs, workers)
    finished = sum(1 for r in results if r["finished"])
    durak = sum(1 for r in results if r["durak_for_test"])
    stalemates = sum(1 for r in results if r["stalemate"])
    transfers = sum(r["transfers"] for r in results)
    reveals = sum(r["reveals"] for r in results)
    rate = durak / max(1, finished)
    return rate, transfers, reveals, stalemates, finished


def run_gates(games: int = 1000, seed_start: int = 0, workers: int = 1) -> list[GateResult]:
    """The full gate suite (T-10.1.2, S-10.2 to S-10.5), 1,000 games per
    check by default."""
    results: list[GateResult] = []

    rates = seat_rates(4, games, seed_start, workers)
    seats = ", ".join(f"{r:.1%}" for r in rates)
    ok = all(0.20 <= r <= 0.30 for r in rates)
    results.append(GateResult(
        f"T-10.1.2 four random agents (max of {seats})", 4, games, games, 0,
        max(rates), "every seat 20%-30%", ok,
    ))

    ablations = (
        ("S-10.2 defence heuristic only", dict(attack=False, transfer=False), 0.20, "<20%"),
        ("S-10.3 attack heuristic only", dict(defence=False, transfer=False), 0.20, "<20%"),
        ("S-10.4 transfer heuristic only", dict(defence=False, attack=False), 0.25, "<=25%, >=1 transfer"),
    )
    for name, flags, limit, target in ablations:
        rate, transfers, reveals, stale, finished = agent_rate(
            4, games, flags, seed_start, workers
        )
        if "S-10.4" in name:
            ok = rate <= limit and transfers >= 1
        else:
            ok = rate < limit
        results.append(GateResult(name, 4, games, finished, stale, rate, target, ok,
                                  transfers, reveals))

    for n in (2, 4, 8):
        limit = 0.6 / n
        rate, transfers, reveals, stale, finished = agent_rate(
            n, games, None, seed_start, workers
        )
        results.append(GateResult(
            f"S-10.5 full heuristic, {n} players", n, games, finished, stale, rate,
            f"<{limit:.1%} (60% of 1/{n})", rate < limit, transfers, reveals,
        ))
    return results


def format_gates(results: list[GateResult]) -> str:
    lines = [
        f"{'check':<58} {'games':>5} {'fin':>5} {'stmt':>5} {'durak':>7}  "
        f"{'target':<22} {'result':<6} transfers reveals"
    ]
    for r in results:
        lines.append(
            f"{r.check:<58} {r.games:>5} {r.finished:>5} {r.stalemates:>5} "
            f"{r.durak_rate:>7.1%}  {r.target:<22} "
            f"{'PASS' if r.passed else 'FAIL':<6} {r.transfers:>9} {r.reveals:>7}"
        )
    return "\n".join(lines)
    return [c / n for c in counts]