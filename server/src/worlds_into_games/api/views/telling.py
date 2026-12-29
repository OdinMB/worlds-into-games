"""A telling's events, and a crossed threshold read again: the steps, beats and step-ends as they
are streamed, the aftermath, and the run after it.

Nothing here reads the road's rolled parts, a clue or a hook: an episode's shown parts and its
aftermath are what the player is told, and the run after a telling comes from `views.run`, the
one gate for what a threshold hides (ADR-0021, ADR-0036). A consequence travels as what the crew
`gained` (good) or `lost` (bad, or grave and marked so), in the story's words, never as a grade.
"""

from typing import Any, Literal

from worlds_into_games.api.view_base import View
from worlds_into_games.api.views.run import ChallengeView, RunView, challenge_view, run_view
from worlds_into_games.arbiter import (
    AppliedConsequence,
    ShownBeat,
    ShownPart,
    StepEnded,
    StepOpened,
    parts_of,
)
from worlds_into_games.content.library import Content
from worlds_into_games.content.models import ConsequenceEntry
from worlds_into_games.run.state import RunState, ThresholdRecord
from worlds_into_games.run.telling import Retold, UntoldKind

__all__ = [
    "AftermathView",
    "BeatView",
    "PastView",
    "StepEndView",
    "ToldView",
    "aftermath_view",
    "part_event",
    "past_view",
    "told_event",
    "untold_event",
]


class ConsequenceView(View):
    name: str
    kind: Literal["gained", "lost"]
    grave: bool
    target: str | None


class StepView(View):
    turn: int
    title: str


class BeatView(View):
    turn: int
    actor: str
    action: str
    target: str | None
    item: str | None
    lights: tuple[str, ...]
    line: str
    pictures: tuple[str, ...]
    close_up: str | None


class StepEndView(View):
    turn: int
    consequence: ConsequenceView | None


class DebriefView(View):
    member: str
    line: str


class AftermathView(View):
    """What follows a crossed threshold's steps: its epilogue and picture, and what the crew
    said. Never what it hid: its rolled parts, its hook and the arbiter's deciding lines stay on
    the server (ADR-0021)."""

    epilogue: str
    picture: str
    debrief: tuple[DebriefView, ...]


class ToldView(AftermathView):
    """The aftermath of the threshold just told, with the run after it."""

    run: RunView


class PartEventView(View):
    """A shown part of a past episode as its telling's event was: the event's name and data."""

    name: Literal["step", "beat", "step-end"]
    data: dict[str, Any]


class UntoldView(View):
    failure: UntoldKind
    run: RunView


class PastView(View):
    """A crossed threshold read again: its challenge's fixed core, its episode's parts as they
    were streamed, and its aftermath. All of it was already sent when the threshold was told, and
    nothing of what the threshold hid: no rolled part, hook or deciding line."""

    challenge: ChallengeView
    parts: tuple[PartEventView, ...]
    told: AftermathView


Event = tuple[str, dict[str, Any]]


def part_event(part: ShownPart | Retold) -> Event:
    """A shown part of the episode, or the word to discard the parts shown, as the event the
    client receives."""
    match part:
        case Retold():
            return "retold", {}
        case StepOpened(turn=turn, title=title):
            return "step", _payload(StepView(turn=turn, title=title))
        case ShownBeat(turn=turn, beat=beat):
            view = BeatView(turn=turn, **beat.model_dump())
            return "beat", _payload(view)
        case StepEnded(turn=turn, consequence=consequence):
            return "step-end", _payload(
                StepEndView(turn=turn, consequence=_applied(consequence))
            )


def _applied(applied: AppliedConsequence | None) -> ConsequenceView | None:
    return _consequence(applied.entry, applied.target) if applied else None


def _consequence(entry: ConsequenceEntry, target: str | None) -> ConsequenceView:
    return ConsequenceView(
        name=entry.name,
        kind="gained" if entry.severity == "good" else "lost",
        grave=entry.severity == "grave",
        target=target,
    )


def aftermath_view(record: ThresholdRecord) -> AftermathView:
    """The aftermath of a crossed threshold of the run, and nothing of what it hid."""
    aftermath = record.episode.aftermath
    return AftermathView(
        epilogue=aftermath.epilogue,
        picture=aftermath.picture,
        debrief=tuple(DebriefView(member=d.member, line=d.line) for d in aftermath.debrief),
    )


def told_event(state: RunState, content: Content) -> Event:
    """The aftermath of the threshold the run crossed last, with the run after it."""
    aftermath = aftermath_view(state.history[-1])
    view = ToldView(**dict(aftermath), run=run_view(state, content, telling=False))
    return "told", _payload(view)


def past_view(state: RunState, index: int, content: Content) -> PastView | None:
    """The run's crossing at `index` in its history (from 0) read again, or None for an index
    not crossed or a crossing whose challenge the content no longer has. Its parts are the
    enforced episode's, with the consequences that stood rebuilt from the content; one the
    content no longer has closes its step with none."""
    if not 0 <= index < len(state.history):
        return None
    record = state.history[index]
    challenge = content.challenges.get(record.challenge)
    if challenge is None:
        return None
    stood = [
        AppliedConsequence(turn=recorded.turn, entry=entry, target=recorded.target)
        for recorded in record.consequences
        if (entry := content.consequences.get(recorded.entry)) is not None
    ]
    parts = (part_event(part) for part in parts_of(record.episode, stood))
    return PastView(
        challenge=challenge_view(challenge),
        parts=tuple(PartEventView.model_validate({"name": n, "data": d}) for n, d in parts),
        told=aftermath_view(record),
    )


def untold_event(state: RunState, content: Content, failure: UntoldKind) -> Event:
    """The threshold was not crossed, and the run as it stands."""
    view = UntoldView(failure=failure, run=run_view(state, content, telling=False))
    return "untold", _payload(view)


def _payload(view: View) -> dict[str, Any]:
    return view.model_dump(mode="json")
