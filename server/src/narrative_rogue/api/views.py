"""What the player may see of the content and of a run: the only projection of either into a
response or a telling's event (ADR-0021).

The client is a public bundle, so nothing here may tell the player what they have to discover.
Of a threshold not yet crossed, only the facts of a part recon turned face-up and the wording of
a clue recon heard leave the server, never a variant's id or `why`, a face-down part's facts, a
clue's id or which part it speaks to; no consequence list or `when`, no rumour's truth, no hook
before its reveal, no wound card nobody holds. Recon at a resting place reaches past the next
threshold (ADR-0031), so a later threshold it reached is sent too, by its challenge's name and
picture and what recon turned up there, and nothing at all of one it did not reach. A crossed
threshold's reveal names its rolled parts and hook by design, and a crossed threshold can be read
again whole (`past_view`), as it was told. The catalogue carries what the player sees anyway: the
crew, items, stances, rites and customs.

The resting places themselves, as offered, marked on the road and kept in the History, are
projected in `rest_views`, which the run's view is built from; what a recon turned up, which
carries facts of thresholds not yet crossed, is projected here alone, for the road ahead and for
the History's visits both, and handed to it.

A consequence travels as what the crew `gained` (good) or `lost` (bad, or grave and marked so),
in the story's words, never as a grade. Pieces travel by id; the client names them from the
catalogue.
"""

from collections.abc import Iterable
from typing import Any, Literal

from narrative_rogue.api.rest_views import (
    ReconClueView,
    ReconFinds,
    ReconPartView,
    RestMarkView,
    RestView,
    RestVisitView,
    heard_at,
    rest_marks,
    rest_view,
    visit_view,
)
from narrative_rogue.api.view_base import View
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
from narrative_rogue.run.state import (
    CrewState,
    FaceUp,
    KnownClue,
    RunState,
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

Phase = Literal["road", "telling", "ended"]
Status = Literal["lost", "wounded", "fresh"]

_SLOT_LABELS: dict[SlotName, str] = {"asks": "What it asks", "forbids": "What it forbids"}


# --- the catalogue -------------------------------------------------------------------------------


class TraitView(View):
    id: str
    name: str
    gift: str
    cost: str


class CrewMemberView(View):
    id: str
    name: str
    old_trade: str
    history: str
    picture: str
    traits: tuple[TraitView, ...]


class PieceView(View):
    """An item, stance, rite or custom; stances have no picture."""

    id: str
    name: str
    description: str
    picture: str | None = None


class CatalogueView(View):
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


class WoundView(View):
    id: str
    name: str
    cost: str


class MemberView(View):
    """A crew member as the run stands: the item they hold, the wounds they hold unscarred and
    their scars, and the threshold they stayed behind at."""

    member: str
    status: Status
    item: str | None
    wounds: tuple[WoundView, ...]
    scars: tuple[TraitView, ...]
    lost_at: int | None


class ChallengeView(View):
    """A challenge's fixed core, which is always true."""

    id: str
    name: str
    kind: str
    picture: str
    opening: str
    signs: tuple[str, ...]
    stakes: str


class ConditionView(View):
    id: str
    name: str
    description: str


class FaceUpView(View):
    """A part of a threshold not yet crossed that recon turned face-up: its slot's label and its
    rolled facts."""

    slot: SlotName
    label: str
    facts: str


class PartView(View):
    """A part of the threshold ahead still face-down: only its slot's label."""

    slot: SlotName
    label: str


class ClueView(View):
    """A clue recon heard: its wording and the name of the resting place it was heard at, never
    which part it speaks to."""

    wording: str
    place: str


class ThresholdView(View):
    """The threshold ahead: its core, its conditions, what the crew have heard of it (never
    whether it is true), its parts face-up and face-down, and the clues recon heard of it."""

    index: int
    challenge: ChallengeView
    conditions: tuple[ConditionView, ...]
    rumours: tuple[str, ...]
    face_up: tuple[FaceUpView, ...]
    face_down: tuple[PartView, ...]
    clues: tuple[ClueView, ...]


class AheadView(View):
    """A threshold after the next that recon reached (ADR-0031): its index, its challenge's id,
    name and picture and nothing more of its core (the owner's answer 2 (a)), and what recon
    turned up there: parts face-up and clues heard."""

    index: int
    challenge: str
    name: str
    picture: str
    face_up: tuple[FaceUpView, ...]
    clues: tuple[ClueView, ...]


# --- the History ---------------------------------------------------------------------------------


class ConsequenceView(View):
    name: str
    kind: Literal["gained", "lost"]
    grave: bool
    target: str | None


class HistoryView(View):
    """A crossed threshold: what the crew gained and lost in the story's words, the items they
    gave up to meet its ask, who stayed behind there, and the visit to the resting place before
    it, if the road brought them to one."""

    index: int
    challenge: str
    name: str
    picture: str | None
    gained: tuple[str, ...]
    lost: tuple[str, ...]
    spent: tuple[str, ...]
    stayed_behind: tuple[str, ...]
    rest: RestVisitView | None


class EndView(View):
    reason: Literal["arrived", "too-few-walk", "left"]
    at: int


class RunView(View):
    """The run as the player may see it: where it stands, the resting places on the road, the
    crew, the spares, the rites and customs the crew know (by id), the threshold ahead, the
    resting place the crew stand at, if any, the later thresholds recon reached, the crossed
    thresholds, and its end."""

    id: str
    phase: Phase
    position: int
    road_length: int
    rests: tuple[RestMarkView, ...]
    crew: tuple[MemberView, ...]
    spares: tuple[str, ...]
    rites: tuple[str, ...]
    customs: tuple[str, ...]
    next: ThresholdView | None
    rest: RestView | None
    ahead: tuple[AheadView, ...]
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
        rests=rest_marks(state, content),
        crew=tuple(_member(member, content) for member in state.crew),
        spares=state.spares,
        rites=state.rites,
        customs=state.customs,
        next=_threshold(state, threshold, content) if threshold else None,
        rest=rest_view(state.rest, content) if threshold and state.rest else None,
        ahead=_ahead(state, content) if threshold else (),
        history=tuple(_history(record, state, content) for record in state.history),
        end=EndView(reason=state.ended.reason, at=state.ended.at) if state.ended else None,
    )


def _phase(state: RunState, *, telling: bool) -> Phase:
    if telling:
        return "telling"
    return "ended" if state.ended else "road"


def _status(member: CrewState) -> Status:
    if not member.walking:
        return "lost"
    return "wounded" if member.wounds else "fresh"


def _challenge_name(challenge_id: str, content: Content) -> str:
    challenge = content.challenges.get(challenge_id)
    return challenge.name if challenge else challenge_id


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


def _threshold(state: RunState, threshold: ThresholdRoll, content: Content) -> ThresholdView:
    """The threshold ahead as the crew know it: only a face-up part's facts are sent."""
    challenge = content.challenges[threshold.challenge]
    return ThresholdView(
        index=state.position,
        challenge=_challenge(challenge),
        conditions=tuple(
            ConditionView(id=c.id, name=c.name, description=c.description)
            for c in (content.conditions[condition] for condition in threshold.conditions)
        ),
        rumours=tuple(content.rumours[rumour].wording for rumour in threshold.rumours),
        face_up=_face_up(state, state.position, content),
        face_down=tuple(
            PartView(slot=slot, label=_slot_label(slot, challenge))
            for slot in state.face_down_at(state.position)
        ),
        clues=_clues(state, state.position, content),
    )


def _ahead(state: RunState, content: Content) -> tuple[AheadView, ...]:
    """Each threshold after the next that recon reached, in road order; nothing of the rest."""
    reached = {face.threshold for face in state.face_up} | {c.threshold for c in state.clues}
    later = sorted(index for index in reached if state.position < index < len(state.road))
    return tuple(_later(state, index, content) for index in later)


def _later(state: RunState, index: int, content: Content) -> AheadView:
    challenge = content.challenges[state.road[index].challenge]
    return AheadView(
        index=index,
        challenge=challenge.id,
        name=challenge.name,
        picture=challenge.picture.id,
        face_up=_face_up(state, index, content),
        clues=_clues(state, index, content),
    )


def _face_up(state: RunState, index: int, content: Content) -> tuple[FaceUpView, ...]:
    """The facts of each part of threshold `index` recon turned face-up."""
    return tuple(
        part
        for face in state.face_up_at(index)
        if (part := _part_view(face, state, content)) is not None
    )


def _clues(state: RunState, index: int, content: Content) -> tuple[ClueView, ...]:
    """The wording of each clue recon heard of threshold `index`, and where it was heard."""
    return tuple(
        ClueView(wording=wording, place=heard_at(known.action, content))
        for known in state.clues_at(index)
        if (wording := _clue_wording(known, content)) is not None
    )


def _part_view(face: FaceUp, state: RunState, content: Content) -> FaceUpView | None:
    """A part recon turned face-up as the player may see it, on the road ahead and in the
    History alike: its slot's label and its rolled facts, never its variant's id or `why`. None
    for a variant the content no longer has."""
    threshold = state.road[face.threshold]
    variant = content.variants.get(threshold.rolled.of(face.part))
    if variant is None:
        return None
    challenge = content.challenges.get(threshold.challenge)
    return FaceUpView(slot=face.part, label=_slot_label(face.part, challenge), facts=variant.facts)


def _clue_wording(known: KnownClue, content: Content) -> str | None:
    """A clue recon heard as the player may see it, on the road ahead and in the History alike:
    its wording, never its id or which part it speaks to. None for a clue the content no longer
    has."""
    clue = content.clues.get(known.clue)
    return clue.wording if clue else None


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


def _history(record: ThresholdRecord, state: RunState, content: Content) -> HistoryView:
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
        rest=(
            visit_view(record.rest, lambda action: _found_by(action, state, content), content)
            if record.rest
            else None
        ),
    )


def _found_by(action_id: str, state: RunState, content: Content) -> ReconFinds:
    """What the recon `action_id` turned up, on whichever threshold, for its line in the History:
    each find as the road ahead shows it, with the threshold's index and its challenge's name."""
    return ReconFinds(
        face_up=tuple(
            ReconPartView(
                index=face.threshold,
                name=_challenge_name(state.road[face.threshold].challenge, content),
                **part.model_dump(),
            )
            for face in state.face_up
            if face.action == action_id and (part := _part_view(face, state, content)) is not None
        ),
        clues=tuple(
            ReconClueView(
                index=known.threshold,
                name=_challenge_name(state.road[known.threshold].challenge, content),
                wording=wording,
            )
            for known in state.clues
            if known.action == action_id
            and (wording := _clue_wording(known, content)) is not None
        ),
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


class RevealPartView(View):
    slot: SlotName
    label: str
    facts: str


class HookView(View):
    line: str
    subject: str | None


class RevealView(View):
    """A crossed threshold turned face-up: its rolled parts, its hook, and what decided it."""

    parts: tuple[RevealPartView, ...]
    hook: HookView | None
    deciding: tuple[str, ...]


class DebriefView(View):
    member: str
    line: str


class AftermathView(View):
    """What follows a crossed threshold's steps: its epilogue and picture, what the crew said,
    and what it turned face-up."""

    epilogue: str
    picture: str
    debrief: tuple[DebriefView, ...]
    reveal: RevealView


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


def _payload(view: View) -> dict[str, Any]:
    return view.model_dump(mode="json")
