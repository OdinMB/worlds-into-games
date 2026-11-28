"""Applying a resolved encounter to the run, and ending the run.

The arbiter has already decided what stands and the server who is Lost (`Resolution`); this
carries it into the run, and is the run's one place where every consequence effect lands: a
wound's card to its member, an item that left out of its holder's hand, a spoil among the
spares, a Lost member stayed behind with their remaining item back among the spares (the
first-playable plan's question 15). No effect lands in the night (ADR-0029): the night before the
threshold moves into its record, and the next night opens plain, with no jobs.
"""

from typing import assert_never

from narrative_rogue.arbiter import EncounterSetup, Resolution
from narrative_rogue.run.state import (
    CrewState,
    Night,
    RecordedConsequence,
    RunEnd,
    RunState,
    SetOut,
    Spend,
    ThresholdRecord,
)

__all__ = ["WALKING_TO_GO_ON", "apply_resolution", "leave", "record_spend"]

# The run ends when fewer than this many crew can still walk (concept/decisions.md, "Run end").
WALKING_TO_GO_ON = 3


def apply_resolution(
    state: RunState,
    setup: EncounterSetup,
    set_out: SetOut,
    resolution: Resolution,
    *,
    attempts: int,
    spend: Spend,
) -> RunState:
    """The run after its next threshold was told as `resolution` under `set_out`, whose setup
    was `setup`, in `attempts` calls costing `spend`."""
    crew = {member.member: member for member in state.crew}
    spares = list(state.spares)
    gained: list[str] = []
    for applied in resolution.consequences:
        effect = applied.entry.effect
        match effect:
            case "wound":
                assert applied.target is not None and applied.entry.card is not None
                holder = crew[applied.target]
                crew[holder.member] = holder.model_copy(
                    update={"wounds": (*holder.wounds, applied.entry.card)}
                )
            case "item-gained":
                assert applied.entry.item is not None
                gained.append(applied.entry.item)
            case "lost" | "item-lost":
                # `members_lost` and `items_gone` carry these, with every other way to lose.
                pass
            case _:
                assert_never(effect)
    _empty_hands(crew, set_out, resolution.items_gone)
    for member_id in resolution.members_lost:
        member = crew[member_id]
        if member.item is not None:
            spares.append(member.item)
        crew[member_id] = member.model_copy(update={"lost_at": state.position, "item": None})
    spares.extend(gained)
    record = ThresholdRecord(
        index=state.position,
        challenge=setup.challenge,
        night=state.night,
        set_out=set_out,
        hook=setup.hook,
        hook_subject=setup.hook_subject,
        episode=resolution.episode,
        consequences=tuple(
            RecordedConsequence(turn=applied.turn, entry=applied.entry.id, target=applied.target)
            for applied in resolution.consequences
        ),
        members_lost=resolution.members_lost,
        items_gone=resolution.items_gone,
        items_gained=tuple(gained),
        attempts=attempts,
        spend=spend,
    )
    after = state.model_copy(
        update={
            "crew": tuple(crew[member.member] for member in state.crew),
            "spares": tuple(spares),
            "night": Night(),
            "history": (*state.history, record),
            "spend": state.spend.plus(spend),
            "position": state.position + 1,
        }
    )
    return after.model_copy(update={"ended": _end(after, state.position)})


def record_spend(state: RunState, spend: Spend) -> RunState:
    """The run after a threshold was left untold: what the attempts cost is added, and the night
    is closed, since Set out ended it (the first-playable plan's question 21). Its jobs, clue and
    face-up parts stand for the next Set out (question 16)."""
    night = state.night.model_copy(update={"closed": True})
    return state.model_copy(update={"spend": state.spend.plus(spend), "night": night})


def leave(state: RunState) -> RunState:
    """The run ended because the player left it to begin a new one (the first-playable plan's
    question 20): `left`, where it stands. `ValueError` for a run that has already ended."""
    if state.ended is not None:
        raise ValueError(f"run {state.id} has already ended")
    return state.model_copy(update={"ended": RunEnd(reason="left", at=state.position)})


def _empty_hands(crew: dict[str, CrewState], set_out: SetOut, items_gone: tuple[str, ...]) -> None:
    """Each forward member who carried an item that left the loadout holds nothing now. An item
    id goes forward at most once, so its holder is the one member who carried it."""
    for choice in set_out.forward:
        member = crew[choice.member]
        if choice.carries_item and member.item in items_gone:
            crew[choice.member] = member.model_copy(update={"item": None})


def _end(state: RunState, at: int) -> RunEnd | None:
    """Fewer than three walking ends the run even on its last threshold; else the road's end."""
    if len(state.walking) < WALKING_TO_GO_ON:
        return RunEnd(reason="too-few-walk", at=at)
    if state.position >= len(state.road):
        return RunEnd(reason="arrived", at=at)
    return None
