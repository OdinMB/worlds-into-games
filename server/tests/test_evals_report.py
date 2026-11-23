"""The run's summary.md: beside the gate table, every cost figure the owner needs to judge spend
(the prices used, each arm's actual spend beside its pre-run projection, the mean per encounter,
per game run and per full run, the grader's spend, the total, the calls with unreported cost),
and, when the budget cap stopped the run, where it stopped and what had been spent.

The assertions look for numbers on one line, never for wording."""

import math
from pathlib import Path

from narrative_rogue.arbiter.episode import Grade
from narrative_rogue.engine.cost import COST_PER_MILLION
from narrative_rogue.evals.arms import ARMS
from narrative_rogue.evals.cost import CostLine, CostProjection
from narrative_rogue.evals.gate_table import gate_table
from narrative_rogue.evals.grader import GRADER_EFFORT, GRADER_MODEL
from narrative_rogue.evals.grader_records import GraderRecord
from narrative_rogue.evals.report import write_summary
from narrative_rogue.evals.results import RunOutcome, read_meta, record_outcome, write_meta
from narrative_rogue.evals.scoring import GAME_RUN_ENCOUNTERS, score_run
from tests.evals_support import CLEAN_CASES, MIX, SET, SUC, clean_run, has_line

CAP = 1.25
# A full bake-off's calls per arm, as the run's meta.json records them.
FULL_RUN = 123


def projected(name: str, model: str, total: float) -> CostLine:
    return CostLine(name, model, True, 10, 5000.0, 2200.0, "assumed", total / 10, total)


def graded(cost: float, grader_grade: Grade, case: str = "anchor") -> GraderRecord:
    return GraderRecord(
        arm="luna-low", role="candidate", case=case, category="anchor", repeat=1,
        model=GRADER_MODEL, called_model=GRADER_MODEL, effort=GRADER_EFFORT, status="ok",
        attempts=1, arbiter_grade=SUC, band=(MIX, SUC), grader_grade=grader_grade, fair=True,
        why="Fits the facts.", error=None, tokens=None, cost_usd=cost,
    )


def test_the_summary_sets_each_arms_spend_beside_its_projection_and_says_where_the_cap_stopped(
    tmp_path: Path,
) -> None:
    cheap = clean_run("luna-low", cost_usd=0.01)
    reference = clean_run("sol-medium", role="reference", cost_usd=0.05)
    failing = clean_run("luna-high", cost_usd=0.02, corrections=["invented_reference"])
    # The last call reported no cost: unknown, never free.
    failing[-1] = failing[-1].model_copy(update={"cost_usd": None})
    records = cheap + reference + failing
    scores = score_run(records, CLEAN_CASES, full_run_calls=FULL_RUN)

    lines = (
        projected("luna-low", "gpt-6-luna", 0.1234),
        projected("sol-medium", "gpt-6-sol", 0.5678),
        projected("luna-high", "gpt-6-luna", 0.2468),
    )
    grader_line = projected("grader", GRADER_MODEL, 0.3579)
    projection_total = math.fsum(line.total_usd for line in (*lines, grader_line))
    write_meta(
        tmp_path, dry_run=False, arms=[ARMS["luna-low"], ARMS["sol-medium"], ARMS["luna-high"]],
        grader_model=GRADER_MODEL, prompt_version="v1", content_hash="c", cases_hash="k",
        arguments={"max_usd": CAP}, full_run_calls_per_arm=FULL_RUN,
        projection=CostProjection(arms=lines, grader=grader_line, total_usd=projection_total),
    )
    # The cap stopped the arbiter's calls, and so the grader before its first call.
    record_outcome(
        tmp_path,
        RunOutcome(
            cap_usd=CAP, spent_usd=0.98, unknown_usd=0.123, planned_calls=40, made_calls=30,
            stopped_before=31, grader_planned=6, grader_graded=2, grader_stopped_before=3,
        ),
    )
    grading = [graded(0.12, SUC), graded(0.08, SET, case="weak-plain")]

    path = write_summary(
        tmp_path, scores, gate_table(scores), meta=read_meta(tmp_path), grading=grading
    )
    text = path.read_text(encoding="utf-8")

    # Per arm, on one row: spend, unreported calls, mean per encounter, per game run, per full
    # run, and the projection made before the run.
    for arm, spent, mean, unreported, before in (
        ("luna-low", 0.10, 0.01, None, 0.1234),
        ("sol-medium", 0.50, 0.05, None, 0.5678),
        ("luna-high", 0.18, 0.02, 1, 0.2468),
    ):
        figures = [spent, mean, mean * GAME_RUN_ENCOUNTERS, mean * FULL_RUN, before]
        if unreported is not None:
            figures.append(unreported)
        assert has_line(text, words=[f"| {arm} |"], numbers=figures), arm
    # The grader's spend beside its projection, and the run's total beside the projected total.
    assert has_line(text, numbers=[0.20, 0.3579])
    assert has_line(text, numbers=[0.98, projection_total])
    # The prices the run used.
    for model in ("gpt-6-luna", "gpt-6-sol"):
        price = COST_PER_MILLION[model]
        assert has_line(text, words=[model], numbers=[price["input"], price["output"]]), model
    # Where the cap stopped the arbiter and the grader, and what had been spent and held.
    assert has_line(text, numbers=[CAP, 31, 40, 0.98, 0.123])
    assert has_line(text, numbers=[CAP, 3, 6, 0.98, 0.123])
    # The grader's disagreement with the band is listed with its case.
    assert has_line(text, words=["luna-low", "weak-plain", "setback"])
