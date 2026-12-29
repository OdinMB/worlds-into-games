"""What the bake-off grader said: one record per graded episode, as the run's `grader.jsonl` holds
it, one record per line, and the verdicts the owner should look at.

A record is a measured call (`evals.measured`) on the episode it graded (arm, case, repeat), with
the grader's own model and effort. It adds the kinds of the arbiter's three picks, and the case's
expectation, both as written (the tokens per turn) and as the kinds each turn accepts (the named
kinds with each named entry's severity), so a record can be judged without the case. Then how the
grader call ended: `ok` with the kind the grader would pick on each turn, whether it calls the
arbiter's picks fair, and why; `invalid` for a verdict that did not give one kind per turn (kept
as given) or did not parse; or `refusal`, `truncated` or `error` (a transport error or timeout that
outlasted its retries). Every grader call that reached the model records its tokens and cost,
failed ones included; a cost of None means it went unreported, never that it was free. The file is
written and read with `evals.measured`'s `append_record` and `read_records`.

A verdict disagrees when one of the grader's kinds is not among those its turn's expectation
accepts, when it calls the arbiter's picks unfair, or when its kinds differ from the arbiter's.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from worlds_into_games.evals.measured import MeasuredCall
from worlds_into_games.evals.picks import PickKind

__all__ = [
    "GRADER_FILE",
    "Disagreement",
    "DisagreementReason",
    "GraderRecord",
    "GraderStatus",
    "disagreements_in",
]

# The file in a run's folder that holds the grader's records.
GRADER_FILE = "grader.jsonl"

GraderStatus = Literal["ok", "refusal", "invalid", "truncated", "error"]

# What one turn's expectation holds: its tokens as written, or the kinds it accepts.
_Tokens = tuple[str, ...]
_Kinds = tuple[PickKind, ...]


class GraderRecord(MeasuredCall):
    """One graded episode. `model` is the grader's model, `called_model` the one actually called
    (the fake in a dry run). `expect` is the case's expectation as written, turn by turn, and
    `expected_kinds` the kinds each turn accepts, worst first."""

    status: GraderStatus
    arbiter_kinds: tuple[PickKind, PickKind, PickKind]
    expect: tuple[_Tokens, _Tokens, _Tokens]
    expected_kinds: tuple[_Kinds, _Kinds, _Kinds]
    grader_kinds: tuple[PickKind, ...] | None
    fair: bool | None
    why: str | None


# --- disagreements --------------------------------------------------------------------------------

DisagreementReason = Literal["outside expectation", "unfair", "differs from arbiter"]


@dataclass(frozen=True)
class Disagreement:
    """A graded episode the owner should look at, and every reason why."""

    record: GraderRecord
    reasons: tuple[DisagreementReason, ...]


def _reasons(record: GraderRecord) -> tuple[DisagreementReason, ...]:
    kinds = record.grader_kinds
    if record.status != "ok" or kinds is None:
        return ()
    reasons: list[DisagreementReason] = []
    if any(
        kind not in accepted for kind, accepted in zip(kinds, record.expected_kinds, strict=True)
    ):
        reasons.append("outside expectation")
    if record.fair is False:
        reasons.append("unfair")
    if kinds != record.arbiter_kinds:
        reasons.append("differs from arbiter")
    return tuple(reasons)


def disagreements_in(records: Iterable[GraderRecord]) -> list[Disagreement]:
    """The graded episodes where the grader disagrees with the expectation or the arbiter, in
    order. A grader call that failed, or gave no kind per turn, gave no verdict to disagree
    with."""
    return [
        Disagreement(record=record, reasons=reasons)
        for record in records
        if (reasons := _reasons(record))
    ]
