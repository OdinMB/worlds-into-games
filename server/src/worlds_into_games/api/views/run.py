"""A run as the player may see it, and the one home of the gate for what a threshold hides
(ADR-0021, ADR-0031, ADR-0036): every projection of the road's rolled parts, a clue or a
rumour leaves the server from this module alone, on the road ahead and in the History both.

The client is a public bundle, so nothing here may tell the player what they have to discover.
Of a threshold not yet crossed, only the facts of a part recon turned face-up and the wording of
a clue recon heard leave the server, never a variant's id or `why`, a face-down part's facts, a
clue's id or which part it speaks to; no consequence list or `when`, no rumour's truth, no hook,
no wound card nobody holds. Recon at a resting place reaches past the next threshold
(ADR-0031), so a later threshold it reached is sent too, by its challenge's name and picture and
what recon turned up there, and nothing at all of one it did not reach. A crossed threshold
keeps its rolled parts, their facts, its hook and the arbiter's deciding lines on the server too
(the owner's decision of 2026-11-29): only what recon turned face-up of it before the crossing
leaves, in the History's visits.

The resting places themselves, as offered, marked on the road and kept in the History, are
projected in `rest_views`, which the run's view is built from; what a recon turned up, which
carries facts of thresholds not yet crossed, is projected here alone, for the road ahead and for
the History's visits both, and handed to it.

A consequence travels as what the crew `gained` (good) or `lost` (bad, or grave and marked so),
in the story's words, never as a grade. Pieces travel by id; the client names them from the
catalogue.
"""

from collections.abc import Iterable
from typing import Literal

from worlds_into_games.api.rest_views import (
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
from worlds_into_games.api.view_base import View
from worlds_into_games.api.views.catalogue import TraitView, trait_view
from worlds_into_games.content.library import Content
from worlds_into_games.content.models import Challenge, SlotName
from worlds_into_games.run.state import (
    CrewState,
    FaceUp,
    KnownClue,
    RunState,
    ThresholdRecord,
    ThresholdRoll,
)

__all__ = [
    "AheadView",
    "ChallengeView",
    "RunView",
    "ThresholdView",
    "challenge_view",
    "run_view",
]

Phase = Literal["road", "telling", "ended"]
Status = Literal["lost", "wounded", "fresh"]

_SLOT_LABELS: dict[SlotName, str] = {"asks": "What it asks", "forbids": "What it forbids"}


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
    """A challenge's fixed core, which is always true, and its passage for the wait before the
    first beat, which tells only what the core shows."""

    id: str
    name: str
    kind: str
    picture: str
    opening: str
    signs: tuple[str, ...]
    stakes: str
    wait_passage: str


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


def challenge_view(challenge: Challenge) -> ChallengeView:
    """A challenge's fixed core as the player reads it, before a crossing and read again."""
    return ChallengeView(
        id=challenge.id,
        name=challenge.name,
        kind=challenge.kind,
        picture=challenge.picture.id,
        opening=challenge.opening,
        signs=challenge.signs,
        stakes=challenge.stakes,
        wait_passage=challenge.wait_passage,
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
            trait_view(scar)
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
        challenge=challenge_view(challenge),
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
