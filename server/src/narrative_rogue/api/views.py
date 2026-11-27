"""What the player may see of the content and of a run: the only projection of either into a
response or a telling's event (ADR-0021).

The client is a public bundle, so nothing here may tell the player what they have to discover:
of a threshold not yet crossed, only the facts of a part turned face-up (by a Scout or a free
scout) and the wording of a clue a member told, never a variant's id or `why`, a face-down
part's facts, a clue's id or which part it speaks to; no consequence list or `when`, no rumour's
truth, no hook before its reveal, no wound card nobody holds. A crossed threshold's reveal names
its rolled parts and hook by design, and a crossed threshold can be read again whole
(`past_view`), as it was told. The catalogue carries what the player sees anyway: the crew,
items, stances, rites and customs.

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
    parts_of,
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
from narrative_rogue.run.night import is_settlement, job_slots
from narrative_rogue.run.state import (
    CrewState,
    HeardClue,
    Job,
    Night,
    RunState,
    ScoutJob,
    TendJob,
    ThresholdRecord,
    ThresholdRoll,
)
from narrative_rogue.run.telling import Retold, UntoldKind

__all__ = [
    "AftermathView",
    "CatalogueView",
    "PastView",
    "RunView",
    "ThresholdView",
    "catalogue_view",
    "part_event",
    "past_view",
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


class FaceUpView(_View):
    """A part of the threshold ahead turned face-up: its slot's label and its rolled facts."""

    slot: SlotName
    label: str
    facts: str


class PartView(_View):
    """A part of the threshold ahead still face-down: only its slot's label."""

    slot: SlotName
    label: str


class ClueView(_View):
    """A clue as a member told it: its wording and who told it, never which part it speaks to."""

    wording: str
    member: str


class ThresholdView(_View):
    """The threshold ahead: its core, its conditions, what the crew have heard of it (never
    whether it is true), its parts face-up and face-down, and the clues members told."""

    index: int
    challenge: ChallengeView
    conditions: tuple[ConditionView, ...]
    rumours: tuple[str, ...]
    face_up: tuple[FaceUpView, ...]
    face_down: tuple[PartView, ...]
    clues: tuple[ClueView, ...]


class JobView(_View):
    """A job worked at the night: a Scout's part, or a Tend's patient and the item it cost (None
    when a good word waived it)."""

    kind: Literal["scout", "tend"]
    member: str
    part: SlotName | None = None
    patient: str | None = None
    item: str | None = None


class NightView(_View):
    """The night before the threshold ahead: whether it is a settlement, its job slots and how
    many are left, the job change carried from the road, the good words left to waive Tend's
    item, who was asked what they remember, the jobs worked, and whether it is closed (the crew
    set out from it and the threshold was left untold: no more jobs or asks)."""

    settlement: bool
    slots: int
    jobs_left: int
    job_change: int
    waivers_left: int
    asked: str | None
    jobs: tuple[JobView, ...]
    closed: bool


class ConsequenceView(_View):
    name: str
    kind: Literal["gained", "lost"]
    grave: bool
    target: str | None


class HistoryView(_View):
    """A crossed threshold: what the crew gained and lost in the story's words, the items they
    gave up to meet its ask, who stayed behind there, and the night before it: its jobs and the
    clue heard."""

    index: int
    challenge: str
    name: str
    picture: str | None
    gained: tuple[str, ...]
    lost: tuple[str, ...]
    spent: tuple[str, ...]
    stayed_behind: tuple[str, ...]
    jobs: tuple[JobView, ...]
    clues: tuple[ClueView, ...]


class EndView(_View):
    reason: Literal["arrived", "too-few-walk", "left"]
    at: int


class RunView(_View):
    """The run as the player may see it. `settlements` are the positions on the road whose camp,
    the night before that threshold, is a settlement."""

    id: str
    phase: Phase
    position: int
    road_length: int
    settlements: tuple[int, ...]
    crew: tuple[MemberView, ...]
    spares: tuple[str, ...]
    next: ThresholdView | None
    night: NightView | None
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
        settlements=tuple(p for p in range(len(state.road)) if is_settlement(p)),
        crew=tuple(_member(member, state.night, content) for member in state.crew),
        spares=state.spares,
        next=_threshold(state.position, threshold, state.night, content) if threshold else None,
        night=_night(state) if threshold else None,
        history=tuple(_history(record, content) for record in state.history),
        end=EndView(reason=state.ended.reason, at=state.ended.at) if state.ended else None,
    )


def _phase(state: RunState, *, telling: bool) -> Phase:
    if telling:
        return "telling"
    return "ended" if state.ended else "night"


def _status(member: CrewState, night: Night) -> Status:
    if not member.walking:
        return "lost"
    if member.wounds:
        return "wounded"
    return "weary" if member.member in night.workers else "fresh"


def _night(state: RunState) -> NightView:
    night = state.night
    slots = job_slots(state)
    return NightView(
        settlement=is_settlement(state.position),
        slots=slots,
        jobs_left=slots - len(night.jobs),
        job_change=night.job_change,
        waivers_left=night.waivers_left,
        asked=night.asked,
        jobs=tuple(_job(job) for job in night.jobs),
        closed=night.closed,
    )


def _job(job: Job) -> JobView:
    match job:
        case ScoutJob():
            return JobView(kind="scout", member=job.member, part=job.part)
        case TendJob():
            return JobView(kind="tend", member=job.member, patient=job.patient, item=job.item)


def _clues(heard: tuple[HeardClue, ...], content: Content) -> tuple[ClueView, ...]:
    return tuple(
        ClueView(wording=clue.wording, member=h.member)
        for h in heard
        if (clue := content.clues.get(h.clue)) is not None
    )


def _member(member: CrewState, night: Night, content: Content) -> MemberView:
    return MemberView(
        member=member.member,
        status=_status(member, night),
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


def _threshold(
    index: int, threshold: ThresholdRoll, night: Night, content: Content
) -> ThresholdView:
    """The threshold ahead as the crew know it tonight: only a face-up part's facts are sent."""
    challenge = content.challenges[threshold.challenge]
    face_up = [
        FaceUpView(slot=slot, label=_slot_label(slot, challenge), facts=variant.facts)
        for slot in night.face_up
        if (variant := content.variants.get(threshold.rolled.of(slot))) is not None
    ]
    return ThresholdView(
        index=index,
        challenge=_challenge(challenge),
        conditions=tuple(
            ConditionView(id=c.id, name=c.name, description=c.description)
            for c in (content.conditions[condition] for condition in threshold.conditions)
        ),
        rumours=tuple(content.rumours[rumour].wording for rumour in threshold.rumours),
        face_up=tuple(face_up),
        face_down=tuple(
            PartView(slot=slot, label=_slot_label(slot, challenge))
            for slot in SLOT_NAMES
            if slot not in night.face_up
        ),
        clues=_clues(night.clues, content),
    )


def _slot_label(slot: SlotName, challenge: Challenge | None) -> str:
    """A part's label: "What it asks", "What it forbids", or the challenge's name for its third
    part, which is part of the fixed core."""
    return _SLOT_LABELS.get(slot) or (challenge.third.name if challenge else slot)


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
        jobs=tuple(_job(job) for job in record.night.jobs),
        clues=_clues(record.night.clues, content),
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


class AftermathView(_View):
    """What follows a crossed threshold's steps: its epilogue and picture, what the crew said,
    and what it turned face-up."""

    epilogue: str
    picture: str
    debrief: tuple[DebriefView, ...]
    reveal: RevealView


class ToldView(AftermathView):
    """The aftermath of the threshold just told, with the run after it."""

    run: RunView


class PartEventView(_View):
    """A shown part of a past episode as its telling's event was: the event's name and data."""

    name: Literal["step", "beat", "step-end"]
    data: dict[str, Any]


class UntoldView(_View):
    failure: UntoldKind
    run: RunView


class PastView(_View):
    """A crossed threshold read again: its challenge's fixed core, its episode's parts as they
    were streamed, and its aftermath. All of it was already sent when the threshold was told."""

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


def aftermath_view(record: ThresholdRecord, state: RunState, content: Content) -> AftermathView:
    """The aftermath and reveal of a crossed threshold of the run."""
    aftermath = record.episode.aftermath
    return AftermathView(
        epilogue=aftermath.epilogue,
        picture=aftermath.picture,
        debrief=tuple(DebriefView(member=d.member, line=d.line) for d in aftermath.debrief),
        reveal=_reveal(record, state.road[record.index], content),
    )


def told_event(state: RunState, content: Content) -> Event:
    """The aftermath and reveal of the threshold the run crossed last, with the run after it."""
    aftermath = aftermath_view(state.history[-1], state, content)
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
        challenge=_challenge(challenge),
        parts=tuple(PartEventView.model_validate({"name": n, "data": d}) for n, d in parts),
        told=aftermath_view(record, state, content),
    )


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
        parts.append(
            RevealPartView(slot=slot, label=_slot_label(slot, challenge), facts=variant.facts)
        )
    hook = content.hooks.get(record.hook) if record.hook else None
    return RevealView(
        parts=tuple(parts),
        hook=HookView(line=hook.line, subject=record.hook_subject) if hook else None,
        deciding=record.episode.judgement.deciding,
    )


def _payload(view: _View) -> dict[str, Any]:
    return view.model_dump(mode="json")
