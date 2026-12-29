"""The `run` command: price the run and show the projection, refuse what must not start, then run
the arms and the grader under one budget cap and write the results.

Every run loads the content and cases, selects arms and cases, and prints the projection of what
the chosen real models would cost (`evals.cost`). Then:

- a dry run goes ahead on the fake model, with no key and no confirmation;
- a paid run refuses outright when any model it would call has no verified price; without `--yes`
  it stops there, having built no model; with `--yes` it refuses to start when the projection
  passes the cap, and otherwise builds each model once, so a missing key fails before any folder
  or call.

The run folder gets `meta.json` before the first call (with the calls per arm of a full bake-off
over every case in the folder, the selection aside), then `calls.jsonl` as calls finish, then
`grader.jsonl` when grading, all under one `SpendGuard`; once the run has ended, its outcome
against the cap goes into `meta.json`, and `scores.json`, `summary.md` and `blind/` are written.
"""

import asyncio
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from worlds_into_games.arbiter.prompt import prompt_version
from worlds_into_games.content.library import Content
from worlds_into_games.content.loader import load_content
from worlds_into_games.engine.llm import get_chat_model
from worlds_into_games.evals.arms import Arm, select_arms
from worlds_into_games.evals.blind import export_blind_pairs
from worlds_into_games.evals.capped_call import CallLimits
from worlds_into_games.evals.cases import (
    EvalCase,
    case_files_hash,
    full_run_calls,
    load_cases,
    select_cases,
)
from worlds_into_games.evals.console import projection_lines, spend_lines
from worlds_into_games.evals.cost import (
    CostProjection,
    SpendGuard,
    project_run_cost,
    require_priced,
)
from worlds_into_games.evals.grader import (
    GRADER_MODEL,
    GRADER_TIER,
    grade_modal_verdicts,
    grader_calls,
)
from worlds_into_games.evals.grader_records import GRADER_FILE
from worlds_into_games.evals.measured import read_records
from worlds_into_games.evals.records import CALLS_FILE, CallRecord
from worlds_into_games.evals.results import (
    RunOutcome,
    default_results_dir,
    make_run_dir,
    record_outcome,
    write_meta,
)
from worlds_into_games.evals.run_folder import (
    CASES_DIR_ARGUMENT,
    CONTENT_DIR_ARGUMENT,
    measured_from,
    write_scored_files,
)
from worlds_into_games.evals.runner import check_keys, run_bakeoff

__all__ = ["SEED", "Refused", "RunOptions", "run_command"]

# Chooses the grader's episodes and the blind pairs, so the two see the same episodes.
SEED = 0


class Refused(Exception):
    """A run that must not start, or arguments it cannot run with."""


@dataclass(frozen=True)
class RunOptions:
    """The `run` command's arguments. `arms` and `cases` None mean the defaults: the default arms,
    every case."""

    arms: Sequence[str] | None
    cases: Sequence[str] | None
    repeats: int
    reword_repeats: int
    grader: bool
    dry_run: bool
    yes: bool
    max_usd: float
    projection_from: Path | None
    stream: bool
    concurrency: int
    rpm: int
    label: str | None
    out: Path | None
    content_dir: Path
    cases_dir: Path

    def as_json(self) -> dict[str, object]:
        """The arguments as meta.json records them, with the folders the run read absolute."""
        return {
            "arms": list(self.arms) if self.arms else None,
            "cases": list(self.cases) if self.cases else None,
            "repeats": self.repeats,
            "reword_repeats": self.reword_repeats,
            "grader": self.grader,
            "dry_run": self.dry_run,
            "max_usd": self.max_usd,
            "projection_from": str(self.projection_from) if self.projection_from else None,
            "stream": self.stream,
            "concurrency": self.concurrency,
            "rpm": self.rpm,
            "label": self.label,
            "out": str(self.out) if self.out else None,
            CONTENT_DIR_ARGUMENT: str(self.content_dir.resolve()),
            CASES_DIR_ARGUMENT: str(self.cases_dir.resolve()),
            "seed": SEED,
        }


@dataclass(frozen=True)
class _Plan:
    """What a run will do and what it would cost, and the calls per arm of a full bake-off over
    every case in the folder, whichever the run selected."""

    arms: list[Arm]
    content: Content
    cases: list[EvalCase]
    projection: CostProjection
    full_run_calls: int

    def models(self, *, grader: bool) -> list[str]:
        return [arm.model for arm in self.arms] + ([GRADER_MODEL] if grader else [])


def run_command(options: RunOptions) -> int:
    """Carry out `run` as the module describes; the exit code (0). Raises `Refused`,
    `UnpricedModelError`, or `MissingApiKeyError` before any folder is made."""
    plan = _plan(options)
    print("\n".join(projection_lines(
        plan.projection, {arm.name: arm.role for arm in plan.arms}, options.max_usd
    )))
    over_cap = plan.projection.total_usd > options.max_usd
    if options.dry_run:
        if over_cap:
            print("Note: a paid run of this would pass the cap; raise --max-usd or narrow it.")
    else:
        require_priced(plan.models(grader=options.grader))
        if not options.yes:
            print(
                "Projection only: nothing was run. "
                + ("It passes the cap: raise --max-usd or narrow the run, then add --yes."
                   if over_cap else "Add --yes to run it.")
            )
            return 0
        if over_cap:
            raise Refused(
                f"the projected ${plan.projection.total_usd:.4f} passes the ${options.max_usd:.2f} "
                f"cap: raise --max-usd or narrow the run (--arms, --cases, --repeats)"
            )
        check_keys(plan.arms)
        if options.grader:
            get_chat_model(GRADER_TIER)

    run_dir = make_run_dir(
        options.out or default_results_dir(),
        options.label or ("dry" if options.dry_run else "bakeoff"),
    )
    write_meta(
        run_dir,
        dry_run=options.dry_run,
        arms=plan.arms,
        grader_model=GRADER_MODEL if options.grader else None,
        prompt_version=prompt_version(plan.content.setting),
        content_hash=plan.content.content_hash(),
        cases_hash=case_files_hash(options.cases_dir),
        arguments=options.as_json(),
        full_run_calls_per_arm=plan.full_run_calls,
        projection=plan.projection,
    )
    outcome = asyncio.run(_run_and_grade(plan, options, run_dir))
    record_outcome(run_dir, outcome)
    scores, grading = write_scored_files(run_dir, plan.cases, plan.content)
    export_blind_pairs(
        run_dir, read_records(run_dir / CALLS_FILE, CallRecord), plan.cases, plan.content, seed=SEED
    )
    print("\n".join(spend_lines(run_dir, scores, grading, outcome, dry_run=options.dry_run)))
    return 0


@contextmanager
def _refusing(*errors: type[Exception]) -> Iterator[None]:
    """Turn `errors` raised inside into `Refused`: arguments the run cannot use."""
    try:
        yield
    except errors as unusable:
        raise Refused(str(unusable)) from unusable


def _plan(options: RunOptions) -> _Plan:
    """Load and select what the run covers, and project its cost. `Refused` for an arm, case or
    earlier run the arguments name that cannot be used; a broken content or case folder raises
    its own `ContentError` or `CaseError`."""
    with _refusing(ValueError):
        arms = select_arms(options.arms)
    content = load_content(options.content_dir)
    loaded = load_cases(options.cases_dir, content)
    with _refusing(ValueError):
        cases = select_cases(loaded, options.cases)
    if not cases:
        raise Refused(f"no case selected from {options.cases_dir}")
    with _refusing(FileNotFoundError, ValueError):
        measured = measured_from(options.projection_from) if options.projection_from else None
    # An arm whose effort has no output assumption needs a measured run to project from.
    with _refusing(ValueError):
        projection = project_run_cost(
            arms,
            cases,
            content,
            repeats=options.repeats,
            reword_repeats=options.reword_repeats,
            measured=measured,
            grader=grader_calls(arms, cases, content) if options.grader else None,
        )
    return _Plan(
        arms=arms,
        content=content,
        cases=cases,
        projection=projection,
        full_run_calls=full_run_calls(loaded),
    )


async def _run_and_grade(plan: _Plan, options: RunOptions, run_dir: Path) -> RunOutcome:
    """The arbiter's calls, then the grader's, under one budget cap; how they ended."""
    guard = SpendGuard(options.max_usd)
    limits = CallLimits(concurrency=options.concurrency, rpm=options.rpm)
    result = await run_bakeoff(
        plan.arms,
        plan.cases,
        plan.content,
        calls_path=run_dir / CALLS_FILE,
        guard=guard,
        dry_run=options.dry_run,
        repeats=options.repeats,
        reword_repeats=options.reword_repeats,
        limits=limits,
        measure_stream=options.stream,
    )
    grading = None
    if options.grader:
        grading = await grade_modal_verdicts(
            result.records,
            plan.cases,
            plan.content,
            grader_path=run_dir / GRADER_FILE,
            guard=guard,
            dry_run=options.dry_run,
            seed=SEED,
            limits=limits,
            stream=options.stream,
        )
    return RunOutcome(
        cap_usd=guard.cap_usd,
        spent_usd=guard.spent_usd,
        unknown_usd=guard.unknown_usd,
        planned_calls=result.planned,
        made_calls=len(result.records),
        stopped_before=result.stopped_before,
        grader_planned=grading.planned if grading else None,
        grader_graded=len(grading.records) if grading else None,
        grader_stopped_before=grading.stopped_before if grading else None,
    )
