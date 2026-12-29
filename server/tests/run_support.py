"""Shared builders for the run engine's tests: the shipped content, loaded once (the fixture
content has too few crew for a run), rolled runs on it, the plain crew and its members, and plain
loadouts."""

from collections.abc import Sequence
from functools import cache

from worlds_into_games.arbiter import RolledParts
from worlds_into_games.content.loader import DEFAULT_SETTING_DIR, Content, load_content
from worlds_into_games.run.roll import new_run
from worlds_into_games.run.state import CrewState, ForwardChoice, RunState, SetOut, ThresholdRoll


@cache
def shipped_content() -> Content:
    return load_content(DEFAULT_SETTING_DIR)


def roster_ids() -> tuple[str, ...]:
    return tuple(shipped_content().crew)


def five() -> tuple[str, ...]:
    """The first five crew members of the roster."""
    return roster_ids()[:5]


def rolled(seed: int = 7, crew: Sequence[str] | None = None) -> RunState:
    """A new run on the shipped content, with the roster's first five unless `crew` is given."""
    return new_run(shipped_content(), seed=seed, crew=tuple(crew) if crew else five())


# Five of the shipped crew, none of whom has the Well of Seven Ropes' trait, its wound or its
# palm rope, so its `nobody` hook holds for them.
PLAIN_CREW = (
    CrewState(member="halima", item="hem-needle"),
    CrewState(member="musa", item="blue-beads"),
    CrewState(member="daoud", item="iron-spade"),
    CrewState(member="selma", item="clay-lamp"),
    CrewState(member="nour", item="tally-cord"),
)


def crew_with(*members: CrewState) -> tuple[CrewState, ...]:
    """The plain crew with the given members in place of theirs."""
    replaced = {member.member: member for member in members}
    return tuple(replaced.get(member.member, member) for member in PLAIN_CREW)


def member(state: RunState, member_id: str) -> CrewState:
    """The run's crew member `member_id`, who must be in it."""
    found = state.member(member_id)
    assert found is not None
    return found


def at_seven_ropes(crew: tuple[CrewState, ...] = PLAIN_CREW, *, seed: int = 7) -> RunState:
    """A new run whose first threshold is the Well of Seven Ropes with each slot's first variant,
    one condition and its first rumour, walked by the given crew."""
    content = shipped_content()
    challenge = content.challenges["seven-ropes"]
    state = rolled(seed)
    threshold = ThresholdRoll(
        challenge=challenge.id,
        rolled=RolledParts(
            asks=challenge.asks.variants[0].id,
            forbids=challenge.forbids.variants[0].id,
            third=challenge.third.variants[0].id,
        ),
        conditions=(next(iter(content.conditions)),),
        rumours=(challenge.rumours[0].id,),
    )
    return state.model_copy(update={"road": (threshold, *state.road[1:]), "crew": crew})


def stance() -> str:
    return next(iter(shipped_content().stances))


def set_out(*members: str, carry: bool = True) -> SetOut:
    """The named members forward, each in the first stance, carrying what they hold."""
    return SetOut(
        forward=tuple(
            ForwardChoice(member=member, stance=stance(), carries_item=carry) for member in members
        )
    )
