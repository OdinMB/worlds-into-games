"""One arbiter call's record, as the run's `calls.jsonl` holds it, one record per line.

A `CallKey` says which call it was: the arm (its role, the model it names and the model actually
called, which is the fake in a dry run), the effort, the prompt version, the case and the repeat.
A `CallRecord` is a measured call (`evals.measured`) that also says how the call ended:

- `ok`: an episode the game could show, with its enforced grade;
- `refusal`, `invalid` (unparseable), `truncated` (cut off at the output cap) and `rejected`
  (parsed but unrepairable): an `ArbiterFailure`, never retried;
- `error`: a transport error or timeout that outlasted its retries, apart from the model's own
  failures and out of the validity denominator.

Every call that reached a model records its tokens and cost, failed ones included; a cost of None
means it went unreported, never that it was free. Calls the budget cap stopped are not records.
The file is written and read with `evals.measured`'s `append_record` and `read_records`.
"""

from typing import Any, Literal

from narrative_rogue.arbiter.episode import Episode, Grade
from narrative_rogue.arbiter.resolve import ArbiterFailure, Resolution, Timing
from narrative_rogue.engine.cost import LLMUsage
from narrative_rogue.evals.measured import CaseCall, MeasuredCall, RecordModel, token_counts

__all__ = [
    "CALLS_FILE",
    "CallKey",
    "CallRecord",
    "CallStatus",
    "CorrectionRecord",
    "Latency",
    "record_of",
]

# The file in a run's folder that holds its call records.
CALLS_FILE = "calls.jsonl"

CallStatus = Literal["ok", "invalid", "truncated", "rejected", "refusal", "error"]

# An episode as JSON: a record keeps it readable even after the schema moves on.
JsonObject = dict[str, Any]


class Latency(RecordModel):
    """Seconds from the start of the call to its first token (reasoning included), to its first
    visible text, to the estimated end of its first beat, and to its end; all but the last need a
    streamed call."""

    first_token_s: float | None
    # Defaulted: run folders written before first text was timed lack it.
    first_text_s: float | None = None
    first_beat_s: float | None
    total_s: float | None


class CorrectionRecord(RecordModel):
    """One change the server made to the episode (`arbiter.corrections.Correction`)."""

    kind: str
    where: str
    detail: str


class CallKey(CaseCall):
    """Which call: the arm and its models, the prompt version, the case and the repeat (from 1)."""

    prompt_version: str


class CallRecord(MeasuredCall):
    """An arbiter call that was made, and how it ended."""

    prompt_version: str
    status: CallStatus
    grade: Grade | None = None
    stop_reason: str | None = None
    raw_episode: JsonObject | None = None
    episode: JsonObject | None = None
    corrections: tuple[CorrectionRecord, ...] = ()
    members_lost: tuple[str, ...] = ()
    # Defaulted: run folders written before items leaving the loadout were recorded lack it.
    items_gone: tuple[str, ...] = ()
    latency: Latency | None = None


def record_of(
    key: CallKey, outcome: Resolution | ArbiterFailure | BaseException, attempts: int
) -> CallRecord:
    """The record of the call `key` names, from how it ended."""
    call = key.model_dump()
    if isinstance(outcome, Resolution):
        return CallRecord(
            **call,
            status="ok",
            attempts=attempts,
            grade=outcome.episode.judgement.grade,
            raw_episode=_json(outcome.raw_episode),
            episode=_json(outcome.episode),
            corrections=tuple(
                CorrectionRecord(kind=c.kind, where=c.where, detail=c.detail)
                for c in outcome.corrections
            ),
            members_lost=outcome.members_lost,
            items_gone=outcome.items_gone,
            **_measured(outcome.usage, outcome.timing),
        )
    if isinstance(outcome, ArbiterFailure):
        return CallRecord(
            **call,
            status=outcome.kind,
            attempts=attempts,
            stop_reason=outcome.stop_reason,
            error=str(outcome),
            raw_episode=_json(outcome.raw_episode),
            **_measured(outcome.usage, outcome.timing),
        )
    return CallRecord(
        **call, status="error", attempts=attempts, error=f"{type(outcome).__name__}: {outcome}"
    )


def _json(episode: Episode | None) -> JsonObject | None:
    return episode.model_dump(mode="json") if episode is not None else None


def _measured(usage: LLMUsage | None, timing: Timing) -> dict[str, Any]:
    """The record fields a call's usage and timing fill."""
    return {
        "tokens": token_counts(usage) if usage else None,
        "cost_usd": usage.cost_usd if usage else None,
        "latency": Latency(
            first_token_s=timing.first_token_s,
            first_text_s=timing.first_text_s,
            first_beat_s=timing.first_beat_s,
            total_s=timing.total_s,
        ),
    }
