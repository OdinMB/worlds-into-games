"""A run folder read back: its scored files written from what it holds, and an earlier run's
measured output per call for a new run's projection.

`write_scored_files` reads the folder's `calls.jsonl`, `grader.jsonl` (when the run had a grader)
and `meta.json`, and writes `scores.json` and `summary.md` from them. A finished run and a later
`score` of its folder both go through it, so the two write the same files. It never touches
`blind/`, where the owner's ratings are.

`rescore` scores a folder again with the content and cases its run used (the folders in its
meta's arguments, which `run_inputs` loads), warning when their files have changed since.
`measured_from` gives an earlier run's mean output tokens per call, per arm and for the grader,
from real calls only
(`evals.cost`). It reads each record for its tokens alone (`evals.measured.CallTokens`), so a
folder from before picks replaced the grade, which `rescore` refuses at its calls, still projects
the next paid run.
"""

from collections.abc import Sequence
from pathlib import Path

from loguru import logger

from worlds_into_games.content.library import Content
from worlds_into_games.content.loader import DEFAULT_SETTING_DIR, load_content
from worlds_into_games.evals.cases import (
    DEFAULT_CASES_DIR,
    EvalCase,
    build_encounter,
    case_files_hash,
    load_cases,
)
from worlds_into_games.evals.cost import GRADER_LINE, mean_output, measured_output_means
from worlds_into_games.evals.gate_table import gate_table
from worlds_into_games.evals.grader_records import GRADER_FILE, GraderRecord
from worlds_into_games.evals.measured import CallTokens, read_records
from worlds_into_games.evals.records import CALLS_FILE, CallRecord
from worlds_into_games.evals.report import write_summary
from worlds_into_games.evals.results import META_FILE, read_meta
from worlds_into_games.evals.scores import RunScores
from worlds_into_games.evals.scoring import score_run

__all__ = [
    "CONTENT_DIR_ARGUMENT",
    "CASES_DIR_ARGUMENT",
    "SCORES_FILE",
    "measured_from",
    "rescore",
    "run_inputs",
    "write_scored_files",
]

SCORES_FILE = "scores.json"
# The keys in meta.json's arguments that name the content and case folders a run used.
CONTENT_DIR_ARGUMENT = "content_dir"
CASES_DIR_ARGUMENT = "cases_dir"


def write_scored_files(
    run_dir: Path, cases: Sequence[EvalCase], content: Content
) -> tuple[RunScores, list[GraderRecord] | None]:
    """Score the calls in `run_dir` against `cases`, their encounters assembled on `content`,
    and write `scores.json` and `summary.md`; return the scores and the grader's records (None
    for a run without a grader). The full-run projection takes the calls per arm the run's
    meta.json recorded, not `cases`, which may have changed since."""
    meta = read_meta(run_dir)
    records = read_records(run_dir / CALLS_FILE, CallRecord)
    grader_path = run_dir / GRADER_FILE
    grading = read_records(grader_path, GraderRecord) if grader_path.is_file() else None
    scores = score_run(
        records,
        cases,
        full_run_calls=meta.full_run_calls_per_arm,
        encounters={case.id: build_encounter(case, content) for case in cases},
    )
    (run_dir / SCORES_FILE).write_text(scores.model_dump_json(indent=2) + "\n", encoding="utf-8")
    write_summary(run_dir, scores, gate_table(scores), meta=meta, grading=grading)
    return scores, grading


def rescore(run_dir: Path) -> RunScores:
    """Write `run_dir`'s scores and summary again from its records, with the content and cases its
    run used; `FileNotFoundError` for a folder that holds no run."""
    content, cases = run_inputs(run_dir)
    scores, _ = write_scored_files(run_dir, cases, content)
    return scores


def run_inputs(run_dir: Path) -> tuple[Content, list[EvalCase]]:
    """The content and cases `run_dir`'s run used, from the folders its meta names, warning when
    their files have changed since; `FileNotFoundError` for a folder that holds no run."""
    if not (run_dir / META_FILE).is_file() or not (run_dir / CALLS_FILE).is_file():
        raise FileNotFoundError(
            f"{run_dir} is not a run folder: it needs a {META_FILE} and a {CALLS_FILE}"
        )
    meta = read_meta(run_dir)
    content_dir = Path(meta.arguments.get(CONTENT_DIR_ARGUMENT) or DEFAULT_SETTING_DIR)
    cases_dir = Path(meta.arguments.get(CASES_DIR_ARGUMENT) or DEFAULT_CASES_DIR)
    content = load_content(content_dir)
    if content.content_hash() != meta.content_hash:
        logger.warning("The content in {} has changed since this run", content_dir)
    if case_files_hash(cases_dir) != meta.cases_hash:
        logger.warning(
            "The cases in {} have changed since this run: expectations may differ", cases_dir
        )
    return content, load_cases(cases_dir, content)


def measured_from(run_dir: Path) -> dict[str, float]:
    """The mean output tokens per call that `run_dir`'s real calls measured, by arm, and for the
    grader under `GRADER_LINE`; `FileNotFoundError` for a folder without calls."""
    calls = run_dir / CALLS_FILE
    if not calls.is_file():
        raise FileNotFoundError(f"{run_dir} holds no {CALLS_FILE} to project from")
    measured = measured_output_means(read_records(calls, CallTokens))
    grader_path = run_dir / GRADER_FILE
    if grader_path.is_file():
        mean = mean_output(read_records(grader_path, CallTokens))
        if mean is not None:
            measured[GRADER_LINE] = mean
    return measured
