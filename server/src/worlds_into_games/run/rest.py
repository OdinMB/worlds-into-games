"""A resting place's actions: trade, recon, tend and learn (ADR-0030).

The run stands at a resting place when the road brought the crew to one before their next
threshold (`RunState.rest`, opened by `run.aftermath`). There the player takes up to
`ACTIONS_PER_REST` of the place's actions, each once, in any order. Each is a pure function from
one `RunState` to the next, or `RestRefused` with every problem found, and every action is
refused once the run has ended. An action takes effect as soon as it is taken and cannot be taken
back. Set out ends the visit: once the crew set out from it and the threshold was left untold, it
is `closed` (`run.aftermath.record_spend`) and takes no more actions. Exchange stays free
throughout (`run.exchange`).

- Cost: an action costs no item or one. The player picks what pays: a spare, or the item a
  walking member carries, naming that member as the payer, whose hand then empties
  (`run.exchange.given_up`; ADR-0038, narrowing ADR-0030). No rule picks it for them.
- Trade: its items join the spares.
- Recon: something still hidden about each threshold within its reach comes to light
  (`run.recon`); a recon with nothing left to reveal there is refused.
- Tend: the wound the player names, held by a walking member, or every walking member's wounds,
  become their scars; tending all needs someone wounded.
- Learn: the player names one of the rites or customs it teaches that the run does not know yet.
"""

from collections.abc import Iterator

from pydantic import BaseModel, ConfigDict

from worlds_into_games.content.library import Content
from worlds_into_games.content.models import (
    Id,
    LearnEffect,
    ReconEffect,
    RestAction,
    TendEffect,
    TradeEffect,
)
from worlds_into_games.run.exchange import given_up, giving_up_problems, walking_problems
from worlds_into_games.run.recon import Revealed, reveal
from worlds_into_games.run.refused import RunRefused
from worlds_into_games.run.state import (
    LearnTaken,
    ReconTaken,
    RestStop,
    RunState,
    TakenAction,
    TendTaken,
    TradeTaken,
)

__all__ = ["ACTIONS_PER_REST", "RestRefused", "TakeAction", "take_action"]

# Actions the player may take at one resting place.
ACTIONS_PER_REST = 3


class TakeAction(BaseModel):
    """The player's request to take one action at the resting place: the action; when it costs an
    item, the item paid and, for an item a walker carries rather than a spare, that walker (the
    payer; None: a spare pays); the member and wound a `tend: one` heals, and the rite or custom
    a learn teaches. The action's kind says which picks it reads; it ignores the rest."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    action: Id
    paid: Id | None = None
    payer: Id | None = None
    patient: Id | None = None
    wound: Id | None = None
    learned: Id | None = None


class RestRefused(RunRefused):
    """An action the run cannot take at its resting place, with every problem found."""


def take_action(state: RunState, content: Content, request: TakeAction) -> RunState:
    """The run after `request`'s action was taken at the resting place, or `RestRefused`."""
    rest = _open_rest(state)
    action = _offered(content, rest, request.action)
    problems = list(_visit_problems(rest, request.action, action))
    revealed = _drawn(state, content, action)
    if action is not None:
        problems.extend(_payment_problems(state, action, request))
        problems.extend(_effect_problems(state, content, action, request, revealed))
    if problems or action is None:
        raise RestRefused(problems)
    after, taken = _applied(_paid(state, request), content, action, request, revealed)
    visit = rest.model_copy(update={"taken": (*rest.taken, taken)})
    return after.model_copy(update={"rest": visit})


def _open_rest(state: RunState) -> RestStop:
    """The resting place the run stands at; `RestRefused` once the run has ended or away from
    one."""
    if state.next_threshold is None:
        raise RestRefused(["the run has ended; no action is taken"])
    if state.rest is None:
        raise RestRefused(["the crew stand at no resting place; no action is taken"])
    return state.rest


def _offered(content: Content, rest: RestStop, action_id: str) -> RestAction | None:
    """The action `action_id` of the place the crew stand at, or None if it offers none such."""
    place = content.resting_places.get(rest.place)
    if place is None:
        return None
    return next((action for action in place.actions if action.id == action_id), None)


def _visit_problems(rest: RestStop, action_id: str, action: RestAction | None) -> Iterator[str]:
    if rest.closed:
        yield "the crew have set out; the visit is over, so no action is taken"
    if len(rest.taken) >= ACTIONS_PER_REST:
        yield f"{ACTIONS_PER_REST} actions are taken here already; that is all a visit allows"
    if action is None:
        yield f"{action_id!r} is not an action of the resting place {rest.place!r}"
    elif any(taken.action == action_id for taken in rest.taken):
        yield f"{action_id!r} is taken already; each action once a visit"


def _payment_problems(state: RunState, action: RestAction, request: TakeAction) -> Iterator[str]:
    if action.cost == 0:
        if request.paid is not None:
            yield f"{action.id!r} costs nothing, so {request.paid!r} is not paid"
        if request.payer is not None:
            yield f"{action.id!r} costs nothing, so {request.payer!r} pays nothing"
    elif request.paid is None:
        yield f"{action.id!r} costs an item; name the item paid, and who carries it if not a spare"
    else:
        yield from giving_up_problems(state, request.paid, request.payer)


def _drawn(state: RunState, content: Content, action: RestAction | None) -> Revealed | None:
    """What a recon action would turn up, drawn once for the check and the taking alike (the
    price paid between them moves nothing the draw reads); None for any other action."""
    if action is None or not isinstance(action.effect, ReconEffect):
        return None
    return reveal(state, content, action.id, action.effect)


def _effect_problems(
    state: RunState,
    content: Content,
    action: RestAction,
    request: TakeAction,
    revealed: Revealed | None,
) -> Iterator[str]:
    match action.effect:
        case TradeEffect():
            return
        case ReconEffect():
            if revealed is None or revealed.nothing:
                # The one refusal a player meets in play (the client cannot see what is still
                # hidden ahead), so it speaks as the book does.
                yield f"{action.name}: {content.setting.book.words.ahead_used_up}"
        case TendEffect() as effect:
            yield from _tend_problems(state, content, effect, request)
        case LearnEffect() as effect:
            yield from _learn_problems(state, content, effect, request.learned)


def _applied(
    state: RunState,
    content: Content,
    action: RestAction,
    request: TakeAction,
    revealed: Revealed | None,
) -> tuple[RunState, TakenAction]:
    """The run after the action's effect, its price already paid, and the action as taken; a
    recon's finds are `revealed`, drawn before the price was paid."""
    match action.effect:
        case TradeEffect(gains=gains):
            after = state.model_copy(update={"spares": (*state.spares, *gains)})
            return after, TradeTaken(action=action.id, paid=request.paid)
        case ReconEffect():
            assert revealed is not None, "drawn by _drawn and checked by _effect_problems"
            after = state.model_copy(
                update={
                    "face_up": (*state.face_up, *revealed.face_up),
                    "clues": (*state.clues, *revealed.clues),
                }
            )
            return after, ReconTaken(action=action.id, paid=request.paid)
        case TendEffect() as effect:
            healed = _to_tend(state, effect, request)
            taken = TendTaken(action=action.id, paid=request.paid, healed=healed)
            return _tended(state, content, healed), taken
        case LearnEffect():
            assert request.learned is not None, "checked by _learn_problems"
            taken = LearnTaken(action=action.id, paid=request.paid, learned=request.learned)
            return _learned(state, content, request.learned), taken


def _paid(state: RunState, request: TakeAction) -> RunState:
    """The run with the item paid given up: one copy out of the spares, or out of the payer's
    hand."""
    if request.paid is None:
        return state
    return given_up(state, request.paid, request.payer)


# --- tend ----------------------------------------------------------------------------------------


def _to_tend(
    state: RunState, effect: TendEffect, request: TakeAction
) -> tuple[tuple[str, str], ...]:
    """The (member, wound) pairs the tend heals: the one named, or every walking member's."""
    match effect.scope:
        case "one":
            if request.patient is None or request.wound is None:
                return ()
            return ((request.patient, request.wound),)
        case "all":
            return tuple(
                (member.member, wound) for member in state.walking for wound in member.wounds
            )


def _tend_problems(
    state: RunState, content: Content, effect: TendEffect, request: TakeAction
) -> Iterator[str]:
    match effect.scope:
        case "one":
            problems = list(_patient_problems(state, request))
        case "all":
            wounded = any(member.wounds for member in state.walking)
            problems = [] if wounded else ["no walker holds a wound to tend"]
    if problems:
        yield from problems
        return
    for _, wound in _to_tend(state, effect, request):
        if wound not in content.wound_cards:
            yield f"the content no longer has the wound card {wound!r}"


def _patient_problems(state: RunState, request: TakeAction) -> Iterator[str]:
    if request.patient is None or request.wound is None:
        yield "name the walker and the wound to tend"
        return
    unable = list(walking_problems(state, request.patient, "be tended"))
    yield from unable
    patient = state.member(request.patient)
    if not unable and patient is not None and request.wound not in patient.wounds:
        yield f"{request.patient!r} holds no {request.wound!r} wound to tend"


def _tended(state: RunState, content: Content, healed: tuple[tuple[str, str], ...]) -> RunState:
    """Each healed wound turned into its scar."""
    crew = {member.member: member for member in state.crew}
    for member_id, wound in healed:
        member = crew[member_id]
        wounds = list(member.wounds)
        wounds.remove(wound)
        scar = content.wound_cards[wound].scar.id
        crew[member_id] = member.model_copy(
            update={"wounds": tuple(wounds), "scars": (*member.scars, scar)}
        )
    return state.model_copy(update={"crew": tuple(crew[member.member] for member in state.crew)})


# --- learn ---------------------------------------------------------------------------------------


def _learn_problems(
    state: RunState, content: Content, effect: LearnEffect, learned: str | None
) -> Iterator[str]:
    if learned is None:
        words = content.setting.words
        yield f"name the {words.the_rite} or {words.the_custom} to learn"
    elif learned not in effect.teaches:
        yield f"{learned!r} is not taught here"
    elif learned in state.rites or learned in state.customs:
        yield f"the crew know {learned!r} already"


def _learned(state: RunState, content: Content, learned: str) -> RunState:
    """The run knowing `learned` too, among its rites or its customs by which it is (the content
    checks keep a learn teaching only rites and customs)."""
    if learned in content.rites:
        return state.model_copy(update={"rites": (*state.rites, learned)})
    return state.model_copy(update={"customs": (*state.customs, learned)})
