"""Which alerts the owner gets, what each says and when it goes out (ADR-0054). Pure: `decide` takes
a kind's row and the time, and answers with the new row and the push, if there is one.

A push holds the words of its template and counts, nothing else: no run id, no crew, no place, no
error. Whoever knows the topic can read it, and nothing here gives a caller a way to put more in.

All of them are silent on the phone, at priority 2 or 1, since visitors can set every one of them
off, and a bot must never make it ring.
"""

from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Literal

__all__ = ["RUNS_PUSHED_A_DAY", "TEMPLATES", "AlertKind", "Push", "Tally", "decide"]


class AlertKind(StrEnum):
    # A run was told its first story by the model. Starting a run asks nothing of a model, and
    # crawlers do it; until 2027-01-02 that was counted, in the row `run-started`.
    run_played = "run-played"
    # A story the player was not told, whatever the reason.
    stories_failing = "stories-failing"
    # A new run was turned away, since the store holds as many as it may.
    runs_full = "runs-full"


@dataclass(frozen=True)
class Tally:
    """One kind's row. `total` counts runs or refusals ever, and for stories those that failed in a
    row; `today` and `pushes` are this kind's events and pushes on the UTC day `day`."""

    total: int = 0
    day: date | None = None
    today: int = 0
    pushes: int = 0
    pushed_at: datetime | None = None


@dataclass(frozen=True)
class Push:
    """One message for the phone. One with a `sequence_id` takes the place of the last with the
    same."""

    title: str
    message: str
    priority: Literal[1, 2]
    tag: str
    sequence_id: str | None = None


@dataclass(frozen=True)
class _Template:
    """A push's words, whose only fields are `total` and `today`."""

    title: str
    message: str
    priority: Literal[1, 2]
    tag: str

    def filled(self, tally: Tally, sequence_id: str | None = None) -> Push:
        counts = {"total": tally.total, "today": tally.today}
        return Push(
            title=self.title.format(**counts),
            message=self.message.format(**counts),
            priority=self.priority,
            tag=self.tag,
            sequence_id=sequence_id,
        )


_ONE_RUN = _Template("Someone is playing", "{total:,} so far", 2, "tada")
_RUNS_TODAY = _Template("Runs played today: {today:,}", "{total:,} in all", 1, "tada")
_STORIES_FAILING = _Template(
    "Stories keep failing",
    "The last {total:,} could not be told. The server's log says why.",
    2,
    "information_source",
)
_RUNS_FULL = _Template(
    "The game is full",
    "New runs are turned away until old ones are deleted.",
    2,
    "information_source",
)
TEMPLATES = (_ONE_RUN, _RUNS_TODAY, _STORIES_FAILING, _RUNS_FULL)

# The totals at which a played run pings by itself: at first every one, so the owner sees whether
# anybody comes, then round numbers.
_FIRST_RUNS = 10
_ROUND_TOTALS = frozenset({25, 50, 100, 250, 500, 1_000, 2_500, 5_000, 10_000})
# How long after the last push of its kind the day's count goes out again.
_COUNT_EVERY = timedelta(hours=1)
# The most pushes about played runs on one UTC day, round totals included, so that a flood of
# them stays a few lines on the phone.
RUNS_PUSHED_A_DAY = 24
# Untold stories in a row before the owner hears of it: one alone is mostly the provider's hiccup.
_FAILURES_BEFORE_ALERT = 2
# How long a trouble that lasts stays silent after its push.
_TROUBLE_EVERY = timedelta(hours=24)


def decide(kind: AlertKind, tally: Tally, now: datetime) -> tuple[Tally, Push | None]:
    """Count one more `kind` at `now`, in UTC, on top of `tally`."""
    same_day = tally.day == now.date()
    counted = Tally(
        total=tally.total + 1,
        day=now.date(),
        today=tally.today + 1 if same_day else 1,
        pushes=tally.pushes if same_day else 0,
        pushed_at=tally.pushed_at,
    )
    push = _push(kind, counted, now)
    if push is None:
        return counted, None
    return replace(counted, pushes=counted.pushes + 1, pushed_at=now), push


def _push(kind: AlertKind, tally: Tally, now: datetime) -> Push | None:
    match kind:
        case AlertKind.run_played:
            return _run_played(tally, now)
        case AlertKind.stories_failing:
            lasting = tally.total >= _FAILURES_BEFORE_ALERT
            due = lasting and _quiet_for(_TROUBLE_EVERY, tally, now)
            return _STORIES_FAILING.filled(tally) if due else None
        case AlertKind.runs_full:
            due = _quiet_for(_TROUBLE_EVERY, tally, now)
            return _RUNS_FULL.filled(tally) if due else None


def _run_played(tally: Tally, now: datetime) -> Push | None:
    if tally.pushes >= RUNS_PUSHED_A_DAY:
        return None
    if tally.total <= _FIRST_RUNS or tally.total in _ROUND_TOTALS:
        return _ONE_RUN.filled(tally)
    if _quiet_for(_COUNT_EVERY, tally, now):
        return _RUNS_TODAY.filled(tally, sequence_id=f"worlds-into-games-{tally.day}")
    return None


def _quiet_for(span: timedelta, tally: Tally, now: datetime) -> bool:
    """Whether this kind has pushed nothing for `span`."""
    return tally.pushed_at is None or now - tally.pushed_at >= span
