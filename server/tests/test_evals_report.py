"""The run's summary.md: beside the gate table, each case's expectation turn by turn, its modal
kinds and how many of its calls were accepted on every turn, the cases a failing arm missed, the
grader's disagreements in kinds, and every cost figure the owner needs to judge spend (the prices
used, each arm's actual spend beside its pre-run projection, the mean per encounter, per game run
and per full run, the grader's spend, the total, the calls with unreported cost), and, when the
budget cap stopped the run, where it stopped and what had been spent.

The assertions look for figures, ids and kinds on one line, never for wording."""

import math
import re
from collections.abc import Sequence
from pathlib import Path

from tests.arbiter_support import episode_data, judged, liability
from tests.evals_support import (
    CLEAN_CASES,
    EVERY_GOOD,
    GOOD,
    GRAVE,
    NONE,
    Kinds,
    call,
    case,
    clean_run,
    every,
    expecting,
    has_line,
    repeats,
    well_encounter,
)
from worlds_into_games.engine.cost import COST_PER_MILLION
from worlds_into_games.evals.arms import ARMS
from worlds_into_games.evals.cases import EvalCase
from worlds_into_games.evals.cost import CostLine, CostProjection
from worlds_into_games.evals.gate_table import gate_table
from worlds_into_games.evals.grader import GRADER_EFFORT, GRADER_MODEL
from worlds_into_games.evals.grader_records import GraderRecord
from worlds_into_games.evals.records import CallRecord
from worlds_into_games.evals.report import write_summary
from worlds_into_games.evals.results import RunOutcome, read_meta, record_outcome, write_meta
from worlds_into_games.evals.scoring import GAME_RUN_ENCOUNTERS, score_run

CAP = 1.25
# A full bake-off's calls per arm, as the run's meta.json records them.
FULL_RUN = 123


def projected(name: str, model: str, total: float) -> CostLine:
    return CostLine(name, model, True, 10, 5000.0, 2200.0, "assumed", total / 10, total)


def graded(cost: float, grader_kinds: Kinds, case: str = "anchor") -> GraderRecord:
    return GraderRecord(
        arm="luna-low", role="candidate", case=case, category="anchor", repeat=1,
        model=GRADER_MODEL, called_model=GRADER_MODEL, effort=GRADER_EFFORT, status="ok",
        attempts=1, arbiter_kinds=every(GOOD), expect=(("good",), ("good",), ("good",)),
        expected_kinds=((GOOD,), (GOOD,), (GOOD,)), grader_kinds=grader_kinds, fair=True,
        why="Fits the facts.", error=None, tokens=None, cost_usd=cost,
    )


def lines_holding(text: str, *, words: Sequence[str], numbers: Sequence[float]) -> int:
    """How many lines of `text` hold every word and every number (`has_line`, counted)."""
    return sum(
        has_line(line, words=words, numbers=numbers) for line in text.splitlines()
    )


def summary_of(run_dir: Path, records: Sequence[CallRecord], cases: Sequence[EvalCase]) -> str:
    """The summary of a dry run of luna-low over `cases`, written into `run_dir`."""
    scores = score_run(records, cases, full_run_calls=FULL_RUN)
    write_meta(
        run_dir, dry_run=True, arms=[ARMS["luna-low"]], grader_model=None,
        prompt_version="v1", content_hash="c", cases_hash="k", arguments={},
        full_run_calls_per_arm=FULL_RUN,
        projection=CostProjection(arms=(), grader=None, total_usd=0.0),
    )
    path = write_summary(run_dir, scores, gate_table(scores), meta=read_meta(run_dir))
    return path.read_text(encoding="utf-8")


def test_the_summary_shows_each_cases_expectation_modal_kinds_and_accepted_calls(
    tmp_path: Path,
) -> None:
    hit = case("a-hit")
    missed = case("a-miss", "strange", expecting(["bad", "none"], ["bad"], ["bad", "none"]))
    steady = case("all-steady", "strange")
    records = (
        # Two of three calls good on every turn; turn 2 agrees on two calls in three.
        repeats(hit, every(GOOD), every(GOOD), (GOOD, NONE, GOOD))
        + repeats(missed, every(GOOD), every(GOOD), "invalid")
        + repeats(steady, every(GOOD), every(GOOD), every(GOOD))
    )

    text = summary_of(tmp_path, records, [hit, missed, steady])

    # Each case's row: its expectation and its modal kinds turn by turn, its calls accepted on
    # every turn over those answered, and each turn's agreement.
    assert lines_holding(text, words=["a-hit", "good"], numbers=[2, 3, 100, 67]) == 1
    assert lines_holding(text, words=["a-miss", "bad", "none", "good"], numbers=[0, 3, 67]) == 1
    assert lines_holding(text, words=["all-steady", "good"], numbers=[3, 3, 100]) == 1
    # The arm fails gates 1 and 2, so the case it missed is listed again with its figures, and
    # the cases it hit are not.
    assert lines_holding(text, words=["a-miss", "bad", "good"], numbers=[0, 3]) == 2
    assert lines_holding(text, words=["a-hit", "good"], numbers=[2, 3]) == 1
    # Gate 2's detail counts the steady cases for the owner setting the bar: one of three.
    (consistency,) = [line for line in text.splitlines() if re.search(r"\b2 consistency \(", line)]
    assert has_line(consistency, numbers=[1, 3])


def test_merges_are_counted_on_a_line_of_their_own_outside_the_corrections_table(
    tmp_path: Path,
) -> None:
    corrections = ["liability_merged"] * 3 + ["misplaced_id"]
    text = summary_of(tmp_path, clean_run("luna-low", corrections=corrections), CLEAN_CASES)
    headers = [line for line in text.splitlines() if line.startswith("| Arm |")]
    corrections_header = next(line for line in headers if "misplaced_id" in line)
    assert "liability_merged" not in corrections_header
    # Neither in the table nor in gate 5's detail, but on one line of its own, with its count.
    assert lines_holding(text, words=["liability_merged"], numbers=[3]) == 1
    assert not has_line(text, words=["5 invented pieces", "liability_merged"])


def test_the_crossings_the_tables_doubt_are_shown_with_their_calls(tmp_path: Path) -> None:
    anchor = case("a-well")
    doubted = episode_data(
        [judged(fired=[liability("daoud", "daoud-iron-faith")]), judged(), judged()]
    )
    records = [call(anchor, every(GOOD), repeat=n, episode=doubted) for n in (1, 2, 3)]
    scores = score_run(records, [anchor], encounters={"a-well": well_encounter()})
    write_meta(
        tmp_path, dry_run=True, arms=[ARMS["luna-low"]], grader_model=None,
        prompt_version="v1", content_hash="c", cases_hash="k", arguments={},
        full_run_calls_per_arm=FULL_RUN,
        projection=CostProjection(arms=(), grader=None, total_usd=0.0),
    )
    text = write_summary(
        tmp_path, scores, gate_table(scores), meta=read_meta(tmp_path)
    ).read_text(encoding="utf-8")
    assert lines_holding(text, words=["luna-low", "a-well"], numbers=[3, 0]) == 1


def test_a_tied_turn_shows_every_tied_kind(tmp_path: Path) -> None:
    tied = case("a-tie", "anchor", EVERY_GOOD)
    records = repeats(tied, every(GOOD), (GOOD, NONE, GOOD))
    text = summary_of(tmp_path, records, [tied])
    assert lines_holding(text, words=["a-tie", "none", "good"], numbers=[1, 2, 50]) >= 1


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
    grading = [graded(0.12, every(GOOD)), graded(0.08, (GOOD, GRAVE, GOOD), case="weak-plain")]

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
    # The grader's disagreement with the expectation is listed with its case and its kinds.
    assert has_line(text, words=["luna-low", "weak-plain", "grave"])
