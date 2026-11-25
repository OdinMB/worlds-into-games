"""What the player may see of the content and of a run: the only projection of either into a
response or a telling's event (ADR-0021).

The client is a public bundle, so nothing here may tell the player what they have to discover:
no variant of a threshold not yet crossed (all are face-down in the first playable), no
consequence list or `when`, no rumour's truth, no hook before its reveal, no wound card nobody
holds. A crossed threshold's reveal names its rolled parts and hook by design. The catalogue
carries what the player sees anyway: the crew, items, stances, rites and customs.

A consequence travels as what the crew `gained` (good) or `lost` (bad, or grave and marked so),
in the story's words, never as a grade. Pieces travel by id; the client names them from the
catalogue.
"""

from collections.abc import Iterable
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from narrative_rogue.arbiter import (
    AppliedConsequence,
    ShownBeat,
    ShownPart,
    StepEnded,
    StepOpened,
)
from narrative_rogue.content.library import Content
from narrative_rogue.content.models import (
    SLOT_NAMES,
    Challenge,
    ConsequenceEntry,
    CrewMember,
    SlotName,
    Trait,
)
from narrative_rogue.run.state import CrewState, RunState, ThresholdRecord, ThresholdRoll
from narrative_rogue.run.telling import Retold, UntoldKind

__all__ = [
    "CatalogueView",
    "RunView",
    "ThresholdView",
    "catalogue_view",
    "part_event",
    "run_view",
    "told_event",
    "untold_event",
]

Phase = Literal["night", "telling", "ended"]
Status = Literal["lost", "wounded", "weary", "fresh"]

_SLOT_LABELS: dict[SlotName, str] = {"asks": "What it asks", "forbids": "What it forbids"}


class _View(BaseModel):
    model_config = ConfigDict(frozen=True)


# --- the catalogue -------------------------------------------------------------------------------


class TraitView(_View):
    id: str
    name: str
    gift: str
    cost: str


class CrewMemberView(_View):
    id: str
    name: str
    old_trade: str
    history: str
    picture: str
    traits: tuple[TraitView, ...]


class PieceView(_View):
    """An item, stance, rite or custom; stances have no picture."""

    id: str
    name: str
    description: str
    picture: str | None = None


class CatalogueView(_View):
    crew: tuple[CrewMemberView, ...]
    items: tuple[PieceView, ...]
    stances: tuple[PieceView, ...]
    rites: tuple[PieceView, ...]
    customs: tuple[PieceView, ...]


def catalogue_view(content: Content) -> CatalogueView:
    return CatalogueView(
        crew=tuple(_crew_member(member) for member in content.crew.values()),
        items=tuple(
            PieceView(id=i.id, name=i.name, description=i.description, picture=i.picture.id)
            for i in content.items.values()
        ),
        stances=tuple(
            PieceView(id=s.id, name=s.name, description=s.description)
            for s in content.stances.values()
        ),
        rites=tuple(
            PieceView(id=r.id, name=r.name, description=r.description, picture=r.picture.id)
            for r in content.rites.values()
        ),
        customs=tuple(
            PieceView(id=c.id, name=c.name, description=c.description, picture=c.picture.id)
            for c in content.customs.values()
        ),
    )


def _crew_member(member: CrewMember) -> CrewMemberView:
    return CrewMemberView(
        id=member.id,
        name=member.name,
        old_trade=member.old_trade,
        history=member.history,
        picture=member.picture.id,
        traits=tuple(_trait(trait) for trait in member.traits),
    )


def _trait(trait: Trait) -> TraitView:
    return TraitView(id=trait.id, name=trait.name, gift=trait.gift, cost=trait.cost)


# --- a run ---------------------------------------------------------------------------------------


class WoundView(_View):
    id: str
    name: str
    cost: str


class MemberView(_View):
    """A crew member as the run stands: the item they hold, the wounds they hold unscarred and
    their scars, and the threshold they stayed behind at."""

    member: str
    status: Status
    item: str | None
    wounds: tuple[WoundView, ...]
    scars: tuple[TraitView, ...]
    lost_at: int | None


class ChallengeView(_View):
    """A challenge's fixed core, which is always true."""

    id: str
    name: str
    kind: str
    picture: str
    opening: str
    signs: tuple[str, ...]
    stakes: str


class ConditionView(_View):
    id: str
    name: str
    description: str


class ThresholdView(_View):
    """The threshold ahead: its core, its conditions, and what the crew have heard of it (never
    whether it is true)."""

    index: int
    challenge: ChallengeView
    conditions: tuple[ConditionView, ...]
    rumours: tuple[str, ...]


class ConsequenceView(_View):
    name: str
    kind: Literal["gained", "lost"]
    grave: bool
    target: str | None


class HistoryView(_View):
    """A crossed threshold: what the crew gained and lost in the story's words, the items they
    gave up to meet its ask, and who stayed behind there."""

    index: int
    challenge: str
    name: str
    picture: str | None
    gained: tuple[str, ...]
    lost: tuple[str, ...]
    spent: tuple[str, ...]
    stayed_behind: tuple[str, ...]


class EndView(_View):
    reason: Literal["arrived", "too-few-walk"]
    at: int


class RunView(_View):
    id: str
    phase: Phase
    position: int
    road_length: int
    crew: tuple[MemberView, ...]
    spares: tuple[str, ...]
    next: ThresholdView | None
    history: tuple[HistoryView, ...]
    end: EndView | None


def run_view(state: RunState, content: Content, *, telling: bool) -> RunView:
    """The run as the player may see it; `telling` while its next threshold is being told."""
    threshold = state.next_threshold
    return RunView(
        id=state.id,
        phase=_phase(state, telling=telling),
        position=state.position,
        road_length=len(state.road),
        crew=tuple(_member(member, content) for member in state.crew),
        spares=state.spares,
        next=_threshold(state.position, threshold, content) if threshold else None,
        history=tuple(_history(record, content) for record in state.history),
        end=EndView(reason=state.ended.reason, at=state.ended.at) if state.ended else None,
    )


def _phase(state: RunState, *, telling: bool) -> Phase:
    if telling:
        return "telling"
    return "ended" if state.ended else "night"


def _status(member: CrewState) -> Status:
    if not member.walking:
        return "lost"
    if member.wounds:
        return "wounded"
    return "weary" if member.weary else "fresh"


def _member(member: CrewState, content: Content) -> MemberView:
    return MemberView(
        member=member.member,
        status=_status(member),
        item=member.item,
        wounds=tuple(
            WoundView(id=card.id, name=card.name, cost=card.cost)
            for card in (content.wound_cards.get(wound) for wound in member.wounds)
            if card is not None
        ),
        scars=tuple(
            _trait(scar)
            for scar in (content.traits.get(scar_id) for scar_id in member.scars)
            if scar is not None
        ),
        lost_at=member.lost_at,
    )


def _threshold(index: int, threshold: ThresholdRoll, content: Content) -> ThresholdView:
    challenge = content.challenges[threshold.challenge]
    return ThresholdView(
        index=index,
        challenge=_challenge(challenge),
        conditions=tuple(
            ConditionView(id=c.id, name=c.name, description=c.description)
            for c in (content.conditions[condition] for condition in threshold.conditions)
        ),
        rumours=tuple(content.rumours[rumour].wording for rumour in threshold.rumours),
    )


def _challenge(challenge: Challenge) -> ChallengeView:
    return ChallengeView(
        id=challenge.id,
        name=challenge.name,
        kind=challenge.kind,
        picture=challenge.picture.id,
        opening=challenge.opening,
        signs=challenge.signs,
        stakes=challenge.stakes,
    )


def _history(record: ThresholdRecord, content: Content) -> HistoryView:
    challenge = content.challenges.get(record.challenge)
    entries = [content.consequences.get(applied.entry) for applied in record.consequences]
    spent = [item for item in record.items_gone if item in record.episode.judgement.spent_on_ask]
    return HistoryView(
        index=record.index,
        challenge=record.challenge,
        name=challenge.name if challenge else record.challenge,
        picture=challenge.picture.id if challenge else None,
        gained=tuple(e.name for e in entries if e is not None and e.severity == "good"),
        lost=tuple(e.name for e in entries if e is not None and e.severity != "good"),
        spent=tuple(_names(spent, content)),
        stayed_behind=record.members_lost,
    )


def _names(item_ids: Iterable[str], content: Content) -> Iterable[str]:
    for item_id in item_ids:
        item = content.items.get(item_id)
        yield item.name if item else item_id


def _consequence(entry: ConsequenceEntry, target: str | None) -> ConsequenceView:
    return ConsequenceView(
        name=entry.name,
        kind="gained" if entry.severity == "good" else "lost",
        grave=entry.severity == "grave",
        target=target,
    )


# --- a telling's events --------------------------------------------------------------------------


class StepView(_View):
    turn: int
    title: str


class BeatView(_View):
    turn: int
    actor: str
    action: str
    target: str | None
    item: str | None
    lights: tuple[str, ...]
    line: str
    pictures: tuple[str, ...]
    close_up: str | None


class StepEndView(_View):
    turn: int
    consequence: ConsequenceView | None


class RevealPartView(_View):
    slot: SlotName
    label: str
    facts: str


class HookView(_View):
    line: str
    subject: str | None


class RevealView(_View):
    """A crossed threshold turned face-up: its rolled parts, its hook, and what decided it."""

    parts: tuple[RevealPartView, ...]
    hook: HookView | None
    deciding: tuple[str, ...]


class DebriefView(_View):
    member: str
    line: str


class ToldView(_View):
    epilogue: str
    picture: str
    debrief: tuple[DebriefView, ...]
    reveal: RevealView
    run: RunView


class UntoldView(_View):
    failure: UntoldKind
    run: RunView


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


def told_event(state: RunState, content: Content) -> Event:
    """The aftermath and reveal of the threshold the run crossed last, with the run after it."""
    record = state.history[-1]
    aftermath = record.episode.aftermath
    view = ToldView(
        epilogue=aftermath.epilogue,
        picture=aftermath.picture,
        debrief=tuple(DebriefView(member=d.member, line=d.line) for d in aftermath.debrief),
        reveal=_reveal(record, state.road[record.index], content),
        run=run_view(state, content, telling=False),
    )
    return "told", _payload(view)


def untold_event(state: RunState, content: Content, failure: UntoldKind) -> Event:
    """The threshold was not crossed, and the run as it stands."""
    view = UntoldView(failure=failure, run=run_view(state, content, telling=False))
    return "untold", _payload(view)


def _reveal(record: ThresholdRecord, threshold: ThresholdRoll, content: Content) -> RevealView:
    challenge = content.challenges.get(threshold.challenge)
    parts: list[RevealPartView] = []
    for slot in SLOT_NAMES:
        variant = content.variants.get(threshold.rolled.of(slot))
        if variant is None:
            continue
        label = _SLOT_LABELS.get(slot) or (challenge.third.name if challenge else slot)
        parts.append(RevealPartView(slot=slot, label=label, facts=variant.facts))
    hook = content.hooks.get(record.hook) if record.hook else None
    return RevealView(
        parts=tuple(parts),
        hook=HookView(line=hook.line, subject=record.hook_subject) if hook else None,
        deciding=record.episode.judgement.deciding,
    )


def _payload(view: _View) -> dict[str, Any]:
    return view.model_dump(mode="json")
