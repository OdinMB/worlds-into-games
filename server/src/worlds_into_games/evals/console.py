"""What a bake-off run prints: its cost projection before anything runs, and where its results
went and what it spent once it is done.

The projection is one row per arm (name, role, model, calls, input and output tokens per call,
whether the output is measured or assumed, cost per call, total), the grader's row when there is
one, the total beside the cap, and the price of each model as `COST_PER_MILLION` holds it.
"""

from collections.abc import Mapping, Sequence
from pathlib import Path

from worlds_into_games.engine.cost import COST_PER_MILLION
from worlds_into_games.evals.blind import BLIND_DIR, PAIRS_FILE, RATINGS_FILE
from worlds_into_games.evals.cost import CostLine, CostProjection
from worlds_into_games.evals.figures import usd
from worlds_into_games.evals.grader_records import GraderRecord
from worlds_into_games.evals.measured import spend_of
from worlds_into_games.evals.report import SUMMARY_FILE, cap_stop_lines
from worlds_into_games.evals.results import RunOutcome
from worlds_into_games.evals.scores import RunScores

__all__ = ["projection_lines", "spend_lines"]

_PRICE_NAMES = (
    ("input", "input"), ("cache_read", "cache read"), ("cache_write", "cache write"),
    ("output", "output"),
)


def _aligned(rows: Sequence[Sequence[str]], right: frozenset[int]) -> list[str]:
    """`rows` as text columns, those numbered in `right` aligned right."""
    widths = [max(len(row[column]) for row in rows) for column in range(len(rows[0]))]
    return [
        "  ".join(
            cell.rjust(width) if column in right else cell.ljust(width)
            for column, (cell, width) in enumerate(zip(row, widths, strict=True))
        ).rstrip()
        for row in rows
    ]


def projection_lines(
    projection: CostProjection, roles: Mapping[str, str], cap_usd: float
) -> list[str]:
    """The projection as printed before a run; `roles` maps each arm's name to its role."""

    def row(line: CostLine, role: str) -> list[str]:
        return [
            line.name,
            role,
            line.model,
            str(line.calls),
            f"{line.input_tokens_per_call:.0f}",
            f"{line.output_tokens_per_call:.0f} ({line.output_source})",
            usd(line.cost_per_call_usd, 6) if line.priced else "unpriced",
            usd(line.total_usd) if line.priced else "unpriced",
        ]

    rows = [
        ["arm", "role", "model", "calls", "input tok/call", "output tok/call", "cost/call",
         "total"],
        *(row(line, roles.get(line.name, "")) for line in projection.arms),
        *([row(projection.grader, "grader")] if projection.grader else []),
    ]
    models = dict.fromkeys(line.model for line in projection.lines)
    return [
        "Cost projection (input estimated from the prompts, no cache reads: an upper bound):",
        *_aligned(rows, right=frozenset({3, 4, 6, 7})),
        f"Projected total {usd(projection.total_usd)}; budget cap {usd(cap_usd, 2)} "
        f"(--max-usd)",
        "Prices used (USD per 1M tokens, COST_PER_MILLION):",
        *(f"  {model}: {_prices(model)}" for model in models),
    ]


def _prices(model: str) -> str:
    price = COST_PER_MILLION.get(model)
    if price is None:
        return "no verified price"
    return ", ".join(f"{name} {price[key]:g}" for key, name in _PRICE_NAMES if key in price)


def spend_lines(
    run_dir: Path,
    scores: RunScores,
    grading: Sequence[GraderRecord] | None,
    outcome: RunOutcome,
    *,
    dry_run: bool,
) -> list[str]:
    """Where a finished run's results are, what each arm and the grader spent, the total, and
    where the budget cap stopped the run, if it did."""
    rows = [
        [arm.arm, usd(arm.cost.spent_usd),
         f"({arm.validity.calls} calls, {arm.cost.calls_without_cost} with unreported cost)"]
        for arm in scores.arms
    ]
    grader_spent, unreported = spend_of(grading or [])
    if grading is not None:
        rows.append(
            ["grader", usd(grader_spent),
             f"({len(grading)} calls, {unreported} with unreported cost)"]
        )
    rows.append(["total", usd(scores.spent_usd + grader_spent), ""])
    blind = run_dir / BLIND_DIR
    return [
        f"Results: {run_dir}",
        "Spent, as the calls reported it"
        + (" (a dry run's fake model costs nothing):" if dry_run else ":"),
        *(f"  {line}" for line in _aligned(rows, right=frozenset({1}))),
        *cap_stop_lines(outcome),
        f"Summary: {run_dir / SUMMARY_FILE}",
        f"Blind pairs: {blind / PAIRS_FILE} (rate them in {RATINGS_FILE}, then run "
        f"`blind-score {run_dir}`)",
    ]
