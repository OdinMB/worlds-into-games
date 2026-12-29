"""The bake-off's gate table and its decision rule, from a scored run (`evals.scores`).

Each arm gets a row of all nine gates: gates 1-6 as `evals.gates` judged them (pass, fail or
untested); gate 7, the owner's blind judgement of the prose, pending (beside it, how often every
decisive piece was lit on screen); gates 8 (latency) and 9 (cost and output length) reported,
never passed or failed. The decision rule ranks the candidate arms that passed gates 1-6, cheapest
mean cost per call first, then fastest p50 total latency (always measured, unlike the first beat,
which needs a streamed call). A reference arm is in the table but never ranked.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from worlds_into_games.evals.arms import ArmRole
from worlds_into_games.evals.figures import seconds, usd
from worlds_into_games.evals.gates import GATE_NAMES
from worlds_into_games.evals.scores import ArmScores, RunScores
from worlds_into_games.evals.scoring import GAME_RUN_ENCOUNTERS

__all__ = ["CellStatus", "GateCell", "GateRow", "GateTable", "RankedArm", "gate_table"]

# A gate verdict's own statuses (`scores.GateStatus`), and the two for gates 7-9.
CellStatus = Literal["pass", "fail", "untested", "pending owner", "reported"]


class _Table(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class GateCell(_Table):
    """One gate for one arm. `status` is pass, fail or untested for gates 1-6, `pending owner`
    for gate 7, and `reported` for gates 8 and 9."""

    gate: int
    name: str
    status: CellStatus
    detail: str


class GateRow(_Table):
    """One arm's gates 1-9; `passed` when it passed every one of gates 1-6."""

    arm: str
    role: ArmRole
    passed: bool
    cells: tuple[GateCell, ...]


class RankedArm(_Table):
    arm: str
    mean_cost_per_call_usd: float | None
    p50_total_s: float | None


class GateTable(_Table):
    """Every arm's row in the run's order, and the decision rule's ranking: the candidate arms
    that passed gates 1-6, cheapest per call first, then fastest p50 total."""

    rows: tuple[GateRow, ...]
    ranking: tuple[RankedArm, ...]


def gate_table(scores: RunScores) -> GateTable:
    """The gate table of a scored run, and its ranking of the passing candidate arms."""
    passing = [arm for arm in scores.arms if arm.role == "candidate" and arm.passed]
    return GateTable(
        rows=tuple(_row(arm) for arm in scores.arms),
        ranking=tuple(
            RankedArm(
                arm=arm.arm,
                mean_cost_per_call_usd=arm.cost.mean_per_call_usd,
                p50_total_s=arm.latency.total.p50,
            )
            for arm in sorted(passing, key=_rank_key)
        ),
    )


def _rank_key(arm: ArmScores) -> tuple[bool, float, bool, float, str]:
    """Cheapest first, then fastest; an unknown cost or latency comes last."""
    cost, p50 = arm.cost.mean_per_call_usd, arm.latency.total.p50
    return (cost is None, cost or 0.0, p50 is None, p50 or 0.0, arm.arm)


def _row(arm: ArmScores) -> GateRow:
    automatic = tuple(
        GateCell(gate=v.gate, name=v.name, status=v.status, detail=v.detail) for v in arm.gates
    )
    reported = (
        GateCell(gate=7, name=GATE_NAMES[7], status="pending owner", detail=_prose_detail(arm)),
        GateCell(gate=8, name=GATE_NAMES[8], status="reported", detail=_latency_detail(arm)),
        GateCell(gate=9, name=GATE_NAMES[9], status="reported", detail=_cost_detail(arm)),
    )
    return GateRow(arm=arm.arm, role=arm.role, passed=arm.passed, cells=(*automatic, *reported))


def _prose_detail(arm: ArmScores) -> str:
    if arm.decisive_lit is None:
        return "blind pairs; no episode with a decisive piece"
    return (
        f"blind pairs; every decisive piece lit in {arm.decisive_lit:.0%} of "
        f"{arm.decisive_episodes} episode(s)"
    )


def _latency_detail(arm: ArmScores) -> str:
    beat, total = arm.latency.first_beat, arm.latency.total
    return (
        f"first beat p50 {seconds(beat.p50)} / p95 {seconds(beat.p95)}; "
        f"total p50 {seconds(total.p50)} / p95 {seconds(total.p95)} / max {seconds(total.max)}"
    )


def _cost_detail(arm: ArmScores) -> str:
    cost, tokens = arm.cost, arm.tokens
    per_call = (
        "no reported cost"
        if cost.mean_per_call_usd is None or cost.game_run_usd is None
        else f"{usd(cost.mean_per_call_usd)} per encounter, {usd(cost.game_run_usd, 3)} per "
        f"{GAME_RUN_ENCOUNTERS}-encounter run"
    )
    unreported = (
        f" ({cost.calls_without_cost} call(s) unreported)" if cost.calls_without_cost else ""
    )
    length = (
        "no ok output measured"
        if tokens.longest_output is None
        else f"longest ok output {tokens.longest_output} tokens, cap "
        f"{tokens.suggested_length_cap}"
    )
    truncated = arm.validity.truncated
    cut_off = f"; {truncated} call(s) cut off at the cap, true need unknown" if truncated else ""
    return f"{per_call}{unreported}; {length}{cut_off}"
