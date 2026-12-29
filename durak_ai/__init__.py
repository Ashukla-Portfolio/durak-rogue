"""Durak Rogue opponent AI (E-03).

Agents choose actions from the engine's legal-action list; the Match
runner validates every answer, and the benchmark harness measures durak
rates (T-10.1.2, S-10.5) and the known-card layer (T-32.1.2). The AI
never imports the UI (checked by tests/test_import_boundaries.py).
"""

from .agents import HeuristicAgent, RandomAgent, cost
from .benchmark import (
    BenchResult,
    GateResult,
    agent_rate,
    format_gates,
    open_book_bus,
    run_benchmark,
    run_gates,
    seat_rates,
)
from .match import (
    AIController,
    HumanController,
    IllegalActionError,
    Match,
    ScriptedController,
    StalemateError,
)

__all__ = [
    "AIController",
    "BenchResult",
    "GateResult",
    "HeuristicAgent",
    "HumanController",
    "IllegalActionError",
    "Match",
    "RandomAgent",
    "ScriptedController",
    "StalemateError",
    "agent_rate",
    "cost",
    "format_gates",
    "open_book_bus",
    "run_benchmark",
    "run_gates",
    "seat_rates",
]