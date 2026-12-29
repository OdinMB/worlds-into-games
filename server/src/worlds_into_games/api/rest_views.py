"""What the player may see of the resting places (ADR-0030): the place the crew stand at as it is
offered, the resting places marked on the road, and each visit as the History keeps it.

This builds on `views.run`'s projection of the run (ADR-0021), which composes these views into the
run's and stays the one gate for what a threshold not yet crossed hides: a recon's finds carry
the facts of such thresholds, so `views.run` projects them and hands them in (`visit_view`'s
`finds`), and nothing here reads the road's rolled parts or a clue. A resting place ahead is not
named. An action's effect travels as the player reads it, by its kind in ADR-0030's closed table;
items, rites and customs travel by id.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import Field

from worlds_into_games.api.view_base import View
from worlds_into_games.content.library import Content
from worlds_into_games.content.models import (
    LearnEffect,
    ReconEffect,
    RestEffect,
    SlotName,
    TendEffect,
    TradeEffect,
)
from worlds_into_games.run.rest import ACTIONS_PER_REST
from worlds_into_games.run.state import (
    LearnTaken,
    ReconTaken,
    RestStop,
    RunState,
    TakenAction,
    TendTaken,
    TradeTaken,
)

__all__ = [
    "EffectView",
    "LearnEffectView",
    "LearnLineView",
    "ReconClueView",
    "ReconEffectView",
    "ReconFinds",
    "ReconLineView",
    "ReconPartView",
    "RestActionView",
    "RestLineView",
    "RestMarkView",
    "RestView",
    "RestVisitView",
    "TendEffectView",
    "TendLineView",
    "TendedView",
    "TradeEffectView",
    "TradeLineView",
    "heard_at",
    "rest_marks",
    "rest_view",
    "visit_view",
]


# --- the resting place the crew stand at ---------------------------------------------------------
# An action's effect as the player reads it, by kind: the items a trade gains, how far a recon
# reaches and whether it turns a part or hears a clue, whom a tend heals, the rites or customs a
# learn teaches.


class TradeEffectView(View):
    kind: Literal["trade"] = "trade"
    gains: tuple[str, ...]


class ReconEffectView(View):
    kind: Literal["recon"] = "recon"
    reveals: Literal["part", "clue"]
    ahead: int


class TendEffectView(View):
    kind: Literal["tend"] = "tend"
    scope: Literal["one", "all"]


class LearnEffectView(View):
    kind: Literal["learn"] = "learn"
    teaches: tuple[str, ...]


EffectView = Annotated[
    TradeEffectView | ReconEffectView | TendEffectView | LearnEffectView,
    Field(discriminator="kind"),
]


class RestActionView(View):
    """One action of the resting place the crew stand at: what the player reads, its price in
    items (0 or 1), whether it is taken this visit, and its effect."""

    id: str
    name: str
    description: str
    cost: int
    taken: bool
    effect: EffectView


class RestView(View):
    """The resting place the crew stand at before the threshold ahead: the place, its actions,
    how many more the visit allows, and whether it is closed (the crew set out from it and the
    threshold was left untold: no more actions)."""

    place: str
    name: str
    picture: str
    description: str
    actions: tuple[RestActionView, ...]
    actions_left: int
    closed: bool


def rest_view(rest: RestStop, content: Content) -> RestView:
    """The resting place the crew stand at, as it is offered this visit."""
    place = content.resting_places[rest.place]
    taken = {action.action for action in rest.taken}
    return RestView(
        place=place.id,
        name=place.name,
        picture=place.picture.id,
        description=place.description,
        actions=tuple(
            RestActionView(
                id=action.id,
                name=action.name,
                description=action.description,
                cost=action.cost,
                taken=action.id in taken,
                effect=_effect(action.effect),
            )
            for action in place.actions
        ),
        actions_left=max(ACTIONS_PER_REST - len(rest.taken), 0),
        closed=rest.closed,
    )


def _effect(
    effect: RestEffect,
) -> TradeEffectView | ReconEffectView | TendEffectView | LearnEffectView:
    match effect:
        case TradeEffect(gains=gains):
            return TradeEffectView(gains=gains)
        case ReconEffect(reveals=reveals, ahead=ahead):
            return ReconEffectView(reveals=reveals, ahead=ahead)
        case TendEffect(scope=scope):
            return TendEffectView(scope=scope)
        case LearnEffect(teaches=teaches):
            return LearnEffectView(teaches=teaches)


# --- the resting places on the road --------------------------------------------------------------


class RestMarkView(View):
    """A resting place on the road: the index of the threshold it stands before, and its name
    once the crew have reached it; None for one ahead."""

    index: int
    name: str | None


def rest_marks(state: RunState, content: Content) -> tuple[RestMarkView, ...]:
    """The resting places on the road, each named once the crew reached it: the visit open now,
    or kept in a crossed threshold's record. One ahead is not named."""
    reached = {record.index: record.rest.place for record in state.history if record.rest}
    if state.rest is not None:
        reached[state.position] = state.rest.place
    return tuple(
        RestMarkView(
            index=index,
            name=_place_name(reached[index], content) if index in reached else None,
        )
        for index, threshold in enumerate(state.road)
        if threshold.rest is not None
    )


def heard_at(action_id: str, content: Content) -> str:
    """The name of the resting place whose action `action_id` is."""
    place = content.owner_of(action_id) if action_id in content.rest_actions else None
    return _place_name(place, content) if place else action_id


def _place_name(place_id: str, content: Content) -> str:
    place = content.resting_places.get(place_id)
    return place.name if place else place_id


# --- a visit in the History ----------------------------------------------------------------------


class ReconPartView(View):
    """A part a recon turned face-up: the threshold's index and its challenge's name, and the
    part as the road ahead shows it (`views.run.FaceUpView`'s slot, label and facts)."""

    index: int
    name: str
    slot: SlotName
    label: str
    facts: str


class ReconClueView(View):
    """A clue a recon heard: the threshold's index and its challenge's name, and its wording."""

    index: int
    name: str
    wording: str


@dataclass(frozen=True)
class ReconFinds:
    """What one recon action turned up, on whichever threshold, as `views.run` projects it."""

    face_up: tuple[ReconPartView, ...] = ()
    clues: tuple[ReconClueView, ...] = ()


class TendedView(View):
    """A wound a tend closed into its scar: the member, and the wound card's name."""

    member: str
    wound: str


# One action taken at a resting place, as History says it: its kind, the action's id and name,
# the item paid for it, and what it gave, in the fields of its kind alone. Each model spells out
# the shared fields so that `kind` leads, as it did when the line was one flat model.


class TradeLineView(View):
    """A trade taken, and the items it gained."""

    kind: Literal["trade"] = "trade"
    action: str
    name: str
    paid: str | None
    gained: tuple[str, ...]


class ReconLineView(View):
    """A recon taken, the parts it turned face-up and the clues it heard."""

    kind: Literal["recon"] = "recon"
    action: str
    name: str
    paid: str | None
    face_up: tuple[ReconPartView, ...]
    clues: tuple[ReconClueView, ...]


class TendLineView(View):
    """A tend taken, and the wounds it closed."""

    kind: Literal["tend"] = "tend"
    action: str
    name: str
    paid: str | None
    tended: tuple[TendedView, ...]


class LearnLineView(View):
    """A learn taken, and the rite or custom learned."""

    kind: Literal["learn"] = "learn"
    action: str
    name: str
    paid: str | None
    learned: str | None


RestLineView = Annotated[
    TradeLineView | ReconLineView | TendLineView | LearnLineView,
    Field(discriminator="kind"),
]


class RestVisitView(View):
    """The visit to the resting place before a crossed threshold: the place's id and name, and
    each action taken there, in order."""

    place: str
    name: str
    taken: tuple[RestLineView, ...]


def visit_view(
    rest: RestStop, finds: Callable[[str], ReconFinds], content: Content
) -> RestVisitView:
    """A visit as the History keeps it; `finds` gives what the recon of a given action id turned
    up, projected by `views.run`."""
    return RestVisitView(
        place=rest.place,
        name=_place_name(rest.place, content),
        taken=tuple(_line(taken, finds, content) for taken in rest.taken),
    )


def _line(
    taken: TakenAction, finds: Callable[[str], ReconFinds], content: Content
) -> TradeLineView | ReconLineView | TendLineView | LearnLineView:
    """One action taken, with what it gave: a trade's gains are its action's, a recon's finds
    are the run's under its id, a tend's and a learn's are on the record."""
    action = content.rest_actions.get(taken.action)
    name = action.name if action else taken.action
    match taken:
        case TradeTaken():
            effect = action.effect if action else None
            gains = effect.gains if isinstance(effect, TradeEffect) else ()
            return TradeLineView(action=taken.action, name=name, paid=taken.paid, gained=gains)
        case ReconTaken():
            found = finds(taken.action)
            return ReconLineView(
                action=taken.action,
                name=name,
                paid=taken.paid,
                face_up=found.face_up,
                clues=found.clues,
            )
        case TendTaken(healed=healed):
            tended = tuple(
                TendedView(member=member, wound=_wound_name(wound, content))
                for member, wound in healed
            )
            return TendLineView(action=taken.action, name=name, paid=taken.paid, tended=tended)
        case LearnTaken(learned=learned):
            return LearnLineView(action=taken.action, name=name, paid=taken.paid, learned=learned)


def _wound_name(wound: str, content: Content) -> str:
    card = content.wound_cards.get(wound)
    return card.name if card else wound
