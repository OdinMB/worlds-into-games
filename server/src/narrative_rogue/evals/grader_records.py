"""What the bake-off grader said: one record per graded episode, as the run's `grader.jsonl` holds
it, one record per line, and the verdicts the owner should look at.

A record is a measured call (`evals.measured`) on the episode it graded (arm, case, repeat), with
the grader's own model and effort. It adds the arbiter's grade and the case's band, and how the
grader call ended: `ok` with the grader's own grade, whether it calls the arbiter's verdict fair,
and why; or `refusal`, `invalid` (unparseable), `truncated` or `error` (a transport error or
timeout that outlasted its retries). Every grader call that reached the model records its tokens
and cost, failed ones included; a cost of None means it went unreported, never that it was free.
The file is written and read with `evals.measured`'s `append_record` and `read_records`.

A verdict disagrees when the grader's grade is outside the case's band, when it calls the
arbiter's verdict unfair, or when its grade differs from the arbiter's.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from narrative_rogue.arbiter.episode import Grade
from narrative_rogue.evals.measured import MeasuredCall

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


class GraderRecord(MeasuredCall):
    """One graded episode. `model` is the grader's model, `called_model` the one actually called
    (the fake in a dry run)."""

    status: GraderStatus
    arbiter_grade: Grade
    band: tuple[Grade, Grade]
    grader_grade: Grade | None
    fair: bool | None
    why: str | None


# --- disagreements --------------------------------------------------------------------------------

DisagreementReason = Literal["outside band", "unfair", "differs from arbiter"]


@dataclass(frozen=True)
class Disagreement:
    """A graded episode the owner should look at, and every reason why."""

    record: GraderRecord
    reasons: tuple[DisagreementReason, ...]


def _reasons(record: GraderRecord) -> tuple[DisagreementReason, ...]:
    grade = record.grader_grade
    if record.status != "ok" or grade is None:
        return ()
    low, high = record.band
    reasons: list[DisagreementReason] = []
    if not low.ordinal <= grade.ordinal <= high.ordinal:
        reasons.append("outside band")
    if record.fair is False:
        reasons.append("unfair")
    if grade != record.arbiter_grade:
        reasons.append("differs from arbiter")
    return tuple(reasons)


def disagreements_in(records: Iterable[GraderRecord]) -> list[Disagreement]:
    """The graded episodes where the grader disagrees with the band or the arbiter, in order. A
    grader call that failed gave no verdict to disagree with."""
    return [
        Disagreement(record=record, reasons=reasons)
        for record in records
        if (reasons := _reasons(record))
    ]
