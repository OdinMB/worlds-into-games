"""Where a bake-off run's results go, and its `meta.json`: what the run was, so its results are
never pooled with another prompt's, content's or case set's.

Results go to `<server folder>/eval-results/` (gitignored), one folder per run named
`<YYYY-MM-DD_HHMM>_<label>`. `meta.json` records the arms with their models and roles, the model a
dry run called instead, the grader's model, the prompt version, the content and case hashes, the
run's arguments, the calls per arm of a full bake-off over the case folder the run read (so its
full-run projection holds when the cases change later), the price of every model in play as
`COST_PER_MILLION` held it (null for an unpriced one), and the cost projection. It is written
before the first call; once the run has
ended, its outcome against the budget cap is added (`record_outcome`), so a summary rewritten
later from the folder still says where the cap stopped it.
"""

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from narrative_rogue.engine.cost import COST_PER_MILLION
from narrative_rogue.evals.arms import Arm
from narrative_rogue.evals.cost import CostLine, CostProjection
from narrative_rogue.evals.fake_model import FAKE_MODEL_NAME

__all__ = [
    "META_FILE",
    "RunMeta",
    "RunOutcome",
    "check_label",
    "default_results_dir",
    "make_run_dir",
    "read_meta",
    "record_outcome",
    "write_meta",
]

META_FILE = "meta.json"
_OUTCOME = "outcome"
_FULL_RUN_CALLS = "full_run_calls_per_arm"

# evals/results.py -> evals -> narrative_rogue -> src -> server
_SERVER_DIR = Path(__file__).resolve().parents[3]

_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def default_results_dir() -> Path:
    """The folder every run's results folder goes in by default: `<server>/eval-results`."""
    return _SERVER_DIR / "eval-results"


def check_label(label: str) -> str:
    """`label` when it can name a run folder (letters, digits, `-` and `_`), else `ValueError`."""
    if not _LABEL.fullmatch(label):
        raise ValueError(f"a run label is letters, digits, '-' and '_', not {label!r}")
    return label


def make_run_dir(parent: Path, label: str, started: datetime | None = None) -> Path:
    """Create and return a new folder in `parent` named `<YYYY-MM-DD_HHMM>_<label>`, with `-2`,
    `-3` and so on added when a run in the same minute took the name. A label is letters, digits,
    `-` and `_`."""
    name = f"{(started or datetime.now()):%Y-%m-%d_%H%M}_{check_label(label)}"
    parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("", *(f"-{n}" for n in range(2, 1000))):
        run_dir = parent / f"{name}{suffix}"
        try:
            run_dir.mkdir()
        except FileExistsError:
            continue
        return run_dir
    raise FileExistsError(f"{parent}: too many runs named {name}")


def write_meta(
    run_dir: Path,
    *,
    dry_run: bool,
    arms: Sequence[Arm],
    grader_model: str | None,
    prompt_version: str,
    content_hash: str,
    cases_hash: str,
    arguments: Mapping[str, object],
    full_run_calls_per_arm: int,
    projection: CostProjection,
) -> Path:
    """Write the run's `meta.json` into `run_dir` and return its path. `arguments` must be JSON."""
    in_play = [arm.model for arm in arms]
    if grader_model is not None:
        in_play.append(grader_model)
    if dry_run:
        in_play.append(FAKE_MODEL_NAME)
    meta = {
        "dry_run": dry_run,
        "arms": [
            {
                "name": arm.name,
                "model": arm.model,
                "role": arm.role,
                "tier": arm.tier.value,
                "backup": arm.backup,
                "effort": arm.effort,
            }
            for arm in arms
        ],
        "called_model": FAKE_MODEL_NAME if dry_run else None,
        "grader_model": grader_model,
        "prompt_version": prompt_version,
        "content_hash": content_hash,
        "cases_hash": cases_hash,
        "arguments": dict(arguments),
        _FULL_RUN_CALLS: full_run_calls_per_arm,
        "prices_usd_per_million": {
            model: COST_PER_MILLION.get(model) for model in dict.fromkeys(in_play)
        },
        "projection": asdict(projection),
    }
    return _write(run_dir, meta)


def _write(run_dir: Path, meta: Mapping[str, object]) -> Path:
    path = run_dir / META_FILE
    path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return path


@dataclass(frozen=True)
class RunOutcome:
    """How a run ended against its budget cap: what the guard counted spent and kept at worst case
    for calls that reported no cost; how many arbiter calls it planned and made, and the place of
    the first one the cap stopped (the N of "stopped before call N of M"); and the same for the
    grader, None throughout for a run without one."""

    cap_usd: float
    spent_usd: float
    unknown_usd: float
    planned_calls: int
    made_calls: int
    stopped_before: int | None
    grader_planned: int | None
    grader_graded: int | None
    grader_stopped_before: int | None


def record_outcome(run_dir: Path, outcome: RunOutcome) -> Path:
    """Add the run's outcome to the `meta.json` in `run_dir`."""
    meta = json.loads((run_dir / META_FILE).read_text(encoding="utf-8"))
    return _write(run_dir, {**meta, _OUTCOME: asdict(outcome)})


@dataclass(frozen=True)
class RunMeta:
    """A run's `meta.json` read back: the parts that scoring and reporting it again need. Its
    `full_run_calls_per_arm` is None for a meta.json written before it was recorded, and its
    `outcome` None for a run that did not finish."""

    dry_run: bool
    prompt_version: str
    content_hash: str
    cases_hash: str
    grader_model: str | None
    arguments: Mapping[str, Any]
    full_run_calls_per_arm: int | None
    prices: Mapping[str, Mapping[str, float] | None]
    projection: CostProjection
    outcome: RunOutcome | None


def read_meta(run_dir: Path) -> RunMeta:
    """The `meta.json` in `run_dir`; `FileNotFoundError` when the folder holds none."""
    meta = json.loads((run_dir / META_FILE).read_text(encoding="utf-8"))
    projection = meta["projection"]
    grader = projection["grader"]
    outcome = meta.get(_OUTCOME)
    return RunMeta(
        dry_run=meta["dry_run"],
        prompt_version=meta["prompt_version"],
        content_hash=meta["content_hash"],
        cases_hash=meta["cases_hash"],
        grader_model=meta["grader_model"],
        arguments=meta["arguments"],
        full_run_calls_per_arm=meta.get(_FULL_RUN_CALLS),
        prices=meta["prices_usd_per_million"],
        projection=CostProjection(
            arms=tuple(CostLine(**line) for line in projection["arms"]),
            grader=CostLine(**grader) if grader else None,
            total_usd=projection["total_usd"],
        ),
        outcome=RunOutcome(**outcome) if outcome else None,
    )
