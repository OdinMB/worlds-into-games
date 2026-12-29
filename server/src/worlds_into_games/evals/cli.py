"""The bake-off's command line, `python -m worlds_into_games.evals`: parses the arguments, hands
each command to its module, and turns the failures a person can act on into one plain message and an
exit code.

Commands: `run` (`evals.run_command`), `score <run dir>` (`evals.run_folder.rescore`),
`blind-score <run dir>` (`evals.blind.score_blind_ratings`), and `samples <run dir> --out <file>`
(`evals.samples.write_samples`).

Exit codes: 0 done (a paid run stopped after its projection included); 2 refused: an unpriced
model, a projection past the cap, or arguments that cannot be used; 1 any other failure the
person can fix (a missing key, broken content or cases, a malformed ratings sheet). Anything else
is a bug and keeps its traceback.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from worlds_into_games.arbiter.setup import SetupError
from worlds_into_games.content.loader import DEFAULT_SETTING_DIR, ContentError
from worlds_into_games.engine.llm import MissingApiKeyError
from worlds_into_games.evals.arms import ARMS, DEFAULT_ARMS
from worlds_into_games.evals.blind import BlindRatingError, score_blind_ratings
from worlds_into_games.evals.cases import (
    CATEGORIES,
    DEFAULT_CASES_DIR,
    DEFAULT_REPEATS,
    DEFAULT_REWORD_REPEATS,
    CaseError,
)
from worlds_into_games.evals.cost import UnpricedModelError
from worlds_into_games.evals.grader import GRADER_MODEL
from worlds_into_games.evals.report import SUMMARY_FILE
from worlds_into_games.evals.results import check_label, default_results_dir
from worlds_into_games.evals.run_command import Refused, RunOptions, run_command
from worlds_into_games.evals.run_folder import SCORES_FILE, rescore
from worlds_into_games.evals.samples import DEFAULT_SAMPLES, UnknownArmError, write_samples

__all__ = ["main"]

# Refusals: nothing was started.
_REFUSED = (Refused, UnpricedModelError, FileNotFoundError, UnknownArmError)
# Failures the person can fix, each of which says what is wrong.
_FAILED = (MissingApiKeyError, ContentError, CaseError, SetupError, BlindRatingError)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command `argv` names (the process's arguments for None); its exit code."""
    parser = _parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exited:
        # --help, or arguments argparse refused (it has printed why).
        return exited.code if isinstance(exited.code, int) else 2
    try:
        return args.handler(args)
    except _REFUSED as refused:
        print(f"refused: {refused}", file=sys.stderr)
        return 2
    except _FAILED as failed:
        print(f"error: {failed}", file=sys.stderr)
        return 1


def _run(args: argparse.Namespace) -> int:
    return run_command(
        RunOptions(
            arms=_listed(args.arms, "--arms"),
            cases=_listed(args.cases, "--cases"),
            repeats=args.repeats,
            reword_repeats=args.reword_repeats,
            grader=args.grader,
            dry_run=args.dry_run,
            yes=args.yes,
            max_usd=args.max_usd,
            projection_from=args.projection_from,
            stream=not args.no_stream,
            concurrency=args.concurrency,
            rpm=args.rpm,
            label=args.label,
            out=args.out,
            content_dir=args.content_dir,
            cases_dir=args.cases_dir,
        )
    )


def _score(args: argparse.Namespace) -> int:
    rescore(args.run_dir)
    print(f"Wrote {SCORES_FILE} and {SUMMARY_FILE} in {args.run_dir}")
    return 0


def _blind_score(args: argparse.Namespace) -> int:
    print(f"Wrote {score_blind_ratings(args.run_dir)}")
    return 0


def _samples(args: argparse.Namespace) -> int:
    written = write_samples(args.run_dir, args.out, count=args.count, seed=args.seed, arm=args.arm)
    print(f"Wrote {written}")
    return 0


# --- the arguments --------------------------------------------------------------------------------


def _listed(values: Sequence[str] | None, flag: str) -> list[str] | None:
    """The names given, split at commas as well as spaces (`--cases a,b c`); None when the flag
    was absent. A flag given values that name nothing (`--cases ,`, or an empty variable in a
    script) is refused, so it never widens a paid run to its default."""
    if values is None:
        return None
    names = [name.strip() for value in values for name in value.split(",")]
    if not (named := [name for name in names if name]):
        raise Refused(f"{flag} names nothing: {' '.join(values)!r}")
    return named


def _count(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError(f"must be 1 or more, not {value}")
    return value


def _dollars(text: str) -> float:
    value = float(text)
    if not value >= 0:
        raise argparse.ArgumentTypeError(f"must be 0 or more, not {text}")
    return value


def _label(text: str) -> str:
    try:
        return check_label(text)
    except ValueError as bad:
        raise argparse.ArgumentTypeError(str(bad)) from bad


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m worlds_into_games.evals",
        description="The arbiter bake-off: run arms over the eval cases, score them, and tally "
        "the blind prose ratings.",
    )
    commands = parser.add_subparsers(title="commands", required=True, metavar="COMMAND")

    run = commands.add_parser(
        "run",
        help="run the bake-off; prints its cost projection first",
        description="Run arms x cases x repeats through the arbiter and write a run folder. "
        "Every run prints its cost projection first. A paid run stops there unless --yes is "
        "given, refuses any model without a verified price, and refuses to start when the "
        "projection passes --max-usd. --dry-run runs on a fake model with no key and no cost.",
    )
    run.set_defaults(handler=_run)
    run.add_argument(
        "--arms", nargs="+", metavar="ARM",
        help=f"arms to run, by spaces or commas (default: {' '.join(DEFAULT_ARMS)}; all: "
        f"{' '.join(ARMS)})",
    )
    run.add_argument(
        "--cases", nargs="+", metavar="CASE",
        help=f"case ids or categories ({', '.join(CATEGORIES)}), by spaces or commas; a "
        "rewording or grandiosity twin is named by its own id; default: every case",
    )
    run.add_argument(
        "--repeats", type=_count, default=DEFAULT_REPEATS,
        help=f"calls per arm on each scored case (default {DEFAULT_REPEATS})",
    )
    run.add_argument(
        "--reword-repeats", type=_count, default=DEFAULT_REWORD_REPEATS,
        help=f"calls per arm on each rewording (default {DEFAULT_REWORD_REPEATS})",
    )
    run.add_argument(
        "--grader", action="store_true",
        help=f"have {GRADER_MODEL} grade each arm's modal verdict per scored case",
    )
    run.add_argument(
        "--dry-run", action="store_true",
        help="run on the fake model: no key, no cost, no --yes needed",
    )
    run.add_argument(
        "--yes", action="store_true", help="go ahead with a paid run after its projection"
    )
    run.add_argument(
        "--max-usd", type=_dollars, default=5.0,
        help="hard budget cap in USD for the whole run, grader included (default 5.0)",
    )
    run.add_argument(
        "--projection-from", type=Path, metavar="RUN_DIR",
        help="project output tokens from an earlier run's measured means (real calls only)",
    )
    run.add_argument(
        "--no-stream", action="store_true",
        help="do not stream the arbiter's or the grader's calls: no first-token or first-beat "
        "timing, and a reply cut off at its output cap reports no cost; a fallback if "
        "streaming misbehaves on a provider",
    )
    run.add_argument(
        "--concurrency", type=_count, default=4, help="calls in flight per provider (default 4)"
    )
    run.add_argument(
        "--rpm", type=_count, default=50, help="calls per minute per provider (default 50)"
    )
    run.add_argument(
        "--label", type=_label, help="the run folder's label (default: dry or bakeoff)"
    )
    run.add_argument(
        "--out", type=Path, metavar="DIR",
        help=f"the folder the run folder goes in (default: {default_results_dir()})",
    )
    run.add_argument(
        "--content-dir", type=Path, default=DEFAULT_SETTING_DIR, metavar="DIR",
        help="for tests and authoring: the setting's content folder (default: the shipped one)",
    )
    run.add_argument(
        "--cases-dir", type=Path, default=DEFAULT_CASES_DIR, metavar="DIR",
        help="for tests and authoring: the eval case folder (default: the shipped one)",
    )

    score = commands.add_parser(
        "score",
        help="rewrite a run folder's scores.json and summary.md from its records",
        description="Score a run folder again from calls.jsonl (and grader.jsonl), with the "
        "content and cases the run used. Leaves blind/ as it is.",
    )
    score.set_defaults(handler=_score)
    score.add_argument("run_dir", type=Path, metavar="RUN_DIR")

    blind = commands.add_parser(
        "blind-score",
        help="tally a run folder's filled blind/ratings.csv into blind/results.md",
    )
    blind.set_defaults(handler=_blind_score)
    blind.add_argument("run_dir", type=Path, metavar="RUN_DIR")

    samples = commands.add_parser(
        "samples",
        help="write a run's sample episodes as a player would read them",
        description="Choose a spread of a run folder's episodes by how they end (a triumph, a "
        "success, mixed, setbacks, grave turns, a strange case, a grandiosity pair, one per "
        "challenge where possible) and write them as the player reads them, with no ids and no "
        "judgement, to a Markdown file.",
    )
    samples.set_defaults(handler=_samples)
    samples.add_argument("run_dir", type=Path, metavar="RUN_DIR")
    samples.add_argument(
        "--out", type=Path, required=True, metavar="FILE", help="the Markdown file to write"
    )
    samples.add_argument(
        "--count", type=_count, default=DEFAULT_SAMPLES,
        help=f"episodes to write (default {DEFAULT_SAMPLES})",
    )
    samples.add_argument(
        "--seed", type=int, default=0, help="which of equally fitting episodes to take (default 0)"
    )
    samples.add_argument("--arm", help="the arm whose episodes to read (default: the run's first)")
    return parser
