"""Rolling a new run from the content: the road, each threshold's parts, conditions and rumour,
the resting places on it, the crew, each holding the item they bring, and the rites and customs
the run starts knowing.

Where resting places stand is decided here alone (`RESTS_EVERY`), and which places stand there:
distinct ones, at least one of them offering a tend (`_drawn_places`). Each is rolled onto its
threshold's `ThresholdRoll.rest`, and the rest of the run reads it from there.

The whole road is rolled when the run starts; the run-tied hook waits for Set out
(`run.threshold`), since an item hook holds only for an item carried forward. Every random choice
draws from its own stream, seeded by the run's seed and the choice's place (`rng_for`), so a
resumed run, a test and a bug report reproduce the same roll, and no choice shifts another
(ADR-0016).

The player picks the starting five, or asks for them to be drawn from the seed (the owner's
"Starting crew", 2026-11-25). Each member brings the one item the content names for them
(`CrewMember.starting_item`), and the run starts with no spares: what the crew carry is all it
has until a resting place or an encounter adds more (ADR-0037). The constants are the game's
rules as the first-playable plan answered its questions 1-3 and 10.
"""

import random
from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

from worlds_into_games.arbiter import RolledParts
from worlds_into_games.content.library import Content
from worlds_into_games.content.models import Challenge, Condition
from worlds_into_games.run.refused import RunRefused
from worlds_into_games.run.state import CREW_SIZE, CrewState, RunState, ThresholdRoll

__all__ = [
    "MAX_FALSE_RUMOURS",
    "RESTS_EVERY",
    "ROAD_LENGTH",
    "START_CUSTOMS",
    "START_RITES",
    "CrewRefused",
    "new_run",
    "rng_for",
    "shortages",
]

# Thresholds on the road. Going to 15 needs 15 challenges first; nothing else counts thresholds.
ROAD_LENGTH = 8
# (The crew's size, `CREW_SIZE`, lives in `run.state`, whose Set out caps its lists by it.)
# False rumours a run may hear in all (a rumour is false when its variant was not rolled).
MAX_FALSE_RUMOURS = 2
# The chance a threshold has two conditions rather than one.
TWO_CONDITIONS_CHANCE = 0.5
# The chance the crew heard a rumour about a threshold before reaching it.
RUMOUR_CHANCE = 0.75
# A resting place stands before every third threshold after the first: after the crew crossed
# three and six on the 8-road (the owner's decisions, 2026-11-28). Each is a different place, and
# one at least offers a tend (`_drawn_places`).
RESTS_EVERY = 3
# Rites and customs the run starts knowing; the rest are learned at resting places.
START_RITES = 2
START_CUSTOMS = 2


class CrewRefused(RunRefused):
    """A starting pick that is not `CREW_SIZE` distinct crew members, with every problem."""


def rng_for(seed: int, *where: str | int) -> random.Random:
    """The random stream for one choice of a run: seeded by the run's seed and the choice's
    place (the threshold's index and the purpose), so streams never share draws."""
    return random.Random(":".join(str(part) for part in (seed, *where)))


def new_run(
    content: Content,
    *,
    seed: int,
    crew: Sequence[str] | None,
    road_length: int = ROAD_LENGTH,
) -> RunState:
    """A new run on `content`: the given five crew members (in any order), or, for None, five
    drawn from the seed, each holding the item they bring, and no spares (ADR-0037). Raises
    `CrewRefused` for a pick that is not five distinct crew members, and `ValueError` when the
    content is too small for a run (`shortages`)."""
    lacking = shortages(content, road_length)
    if lacking:
        raise ValueError("; ".join(lacking))
    members = _picked(content, crew) if crew is not None else _drawn_crew(content, seed)
    return RunState(
        id=uuid4().hex,
        seed=seed,
        content_hash=content.content_hash(),
        created=datetime.now(UTC),
        road=_with_rests(content, seed, _road(content, seed, road_length)),
        crew=tuple(
            CrewState(member=member, item=content.crew[member].starting_item)
            for member in members
        ),
        rites=_known_at_start(list(content.rites), START_RITES, rng_for(seed, "rites")),
        customs=_known_at_start(list(content.customs), START_CUSTOMS, rng_for(seed, "customs")),
    )


def shortages(content: Content, road_length: int = ROAD_LENGTH) -> tuple[str, ...]:
    """Every reason the content is too small for a run on a road of `road_length`; none when it
    is large enough. Asked before anything is played (`run.playable`), so a small setting never
    reaches a player."""
    rests = len(_rest_positions(road_length))
    places = content.resting_places
    lacking: list[str] = []
    if len(content.challenges) < road_length:
        lacking.append(
            f"a road of {road_length} needs {road_length} challenges; the content has "
            f"{len(content.challenges)}"
        )
    if len(content.crew) < CREW_SIZE:
        lacking.append(f"a run needs {CREW_SIZE} crew members; the content has {len(content.crew)}")
    if len(places) < rests:
        lacking.append(f"a road needs {rests} resting places; the content has {len(places)}")
    if rests and not any(place.offers_tend for place in places.values()):
        lacking.append("a road with resting places needs one that offers a tend; none does")
    for kind, known, count in (
        ("rites", content.rites, START_RITES),
        ("customs", content.customs, START_CUSTOMS),
    ):
        if len(known) < count:
            lacking.append(f"a run starts knowing {count} {kind}; the content has {len(known)}")
    if not content.stances:
        lacking.append("whoever steps forward takes a stance; the content has none")
    return tuple(lacking)


def _picked(content: Content, crew: Sequence[str]) -> tuple[str, ...]:
    """The player's five, in roster order, so the order they were picked in changes nothing."""
    problems: list[str] = []
    if len(crew) != CREW_SIZE:
        problems.append(f"pick {CREW_SIZE} crew members, not {len(crew)}")
    seen: set[str] = set()
    for member in crew:
        if member in seen:
            problems.append(f"{member!r} is picked twice")
        seen.add(member)
        if member not in content.crew:
            problems.append(f"{member!r} is not a crew member")
    if problems:
        raise CrewRefused(problems)
    return tuple(member for member in content.crew if member in seen)


def _drawn_crew(content: Content, seed: int) -> tuple[str, ...]:
    roster = list(content.crew)
    drawn = set(rng_for(seed, "crew").sample(roster, CREW_SIZE))
    return tuple(member for member in roster if member in drawn)


def _road(content: Content, seed: int, length: int) -> tuple[ThresholdRoll, ...]:
    order = rng_for(seed, "road").sample(sorted(content.challenges), length)
    road: list[ThresholdRoll] = []
    false_rumours = 0
    for index, challenge_id in enumerate(order):
        challenge = content.challenges[challenge_id]
        rolled = _parts(challenge, seed, index)
        rumours = _rumour(content, challenge, rolled, seed, index, false_rumours)
        false_rumours += sum(not _is_true(content, rumour, rolled) for rumour in rumours)
        road.append(
            ThresholdRoll(
                challenge=challenge_id,
                rolled=rolled,
                conditions=_conditions(content, seed, index),
                rumours=rumours,
            )
        )
    return tuple(road)


def _rest_positions(length: int) -> range:
    """The thresholds of a road of `length` that the crew reach by way of a resting place."""
    return range(RESTS_EVERY, length, RESTS_EVERY)


def _with_rests(
    content: Content, seed: int, road: tuple[ThresholdRoll, ...]
) -> tuple[ThresholdRoll, ...]:
    """The road with a resting place (`_drawn_places`) before each threshold that has one."""
    positions = _rest_positions(len(road))
    places = dict(zip(positions, _drawn_places(content, seed, len(positions)), strict=True))
    return tuple(
        threshold.model_copy(update={"rest": places[index]}) if index in places else threshold
        for index, threshold in enumerate(road)
    )


def _drawn_places(content: Content, seed: int, count: int) -> list[str]:
    """`count` distinct resting places for a road, at least one of which offers a tend, so no
    road leaves the crew without a place to treat a wound (the owner's decision, ADR-0032). A
    draw without one is drawn again on the same stream: every draw that holds one stays equally
    likely, and a seed whose first draw holds one keeps its places. `shortages` has seen to it
    that there is one, or the drawing would never end."""
    if count == 0:
        return []
    pool = sorted(content.resting_places)
    tending = {place for place in pool if content.resting_places[place].offers_tend}
    rng = rng_for(seed, "rests")
    while True:
        drawn = rng.sample(pool, count)
        if tending.intersection(drawn):
            return drawn


def _known_at_start(pieces: list[str], count: int, rng: random.Random) -> tuple[str, ...]:
    """`count` of the content's `pieces` (its rites or its customs), in content order."""
    known = set(rng.sample(pieces, count))
    return tuple(piece for piece in pieces if piece in known)


def _parts(challenge: Challenge, seed: int, index: int) -> RolledParts:
    rng = rng_for(seed, index, "parts")
    return RolledParts(
        asks=rng.choice(challenge.asks.variants).id,
        forbids=rng.choice(challenge.forbids.variants).id,
        third=rng.choice(challenge.third.variants).id,
    )


def _conditions(content: Content, seed: int, index: int) -> tuple[str, ...]:
    """One condition, or two from different families."""
    rng = rng_for(seed, index, "conditions")
    by_family: dict[str, list[Condition]] = {}
    for condition in content.conditions.values():
        by_family.setdefault(condition.family, []).append(condition)
    count = 2 if rng.random() < TWO_CONDITIONS_CHANCE else 1
    families = rng.sample(list(by_family), min(count, len(by_family)))
    return tuple(rng.choice(by_family[family]).id for family in families)


def _rumour(
    content: Content,
    challenge: Challenge,
    rolled: RolledParts,
    seed: int,
    index: int,
    false_so_far: int,
) -> tuple[str, ...]:
    """The rumour heard before this threshold, if any: one of the challenge's that keeps the
    run's false rumours within `MAX_FALSE_RUMOURS`."""
    rng = rng_for(seed, index, "rumour")
    if rng.random() >= RUMOUR_CHANCE:
        return ()
    hearable = [
        rumour.id
        for rumour in challenge.rumours
        if false_so_far < MAX_FALSE_RUMOURS or _is_true(content, rumour.id, rolled)
    ]
    return (rng.choice(hearable),) if hearable else ()


def _is_true(content: Content, rumour_id: str, rolled: RolledParts) -> bool:
    variant = content.rumours[rumour_id].variant
    return variant in (rolled.asks, rolled.forbids, rolled.third)
