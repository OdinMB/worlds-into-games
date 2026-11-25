"""What the game selects for one encounter, and every way that selection can contradict the content.

`EncounterSetup` is what the run engine (`run/threshold.py`) and the eval cases hand over: the
challenge and its rolled variants, the conditions, the run-tied hook, the roster, the beliefs held
and the loadout. `find_setup_problems` lists every inconsistency at once;
`arbiter.encounter.assemble_encounter` refuses a setup with any and builds from one without.
`hook_subjects` names who may be a hook's subject by the same rule the check applies.
"""

from collections import Counter
from collections.abc import Iterable, Iterator, Sequence

from pydantic import BaseModel, ConfigDict

from narrative_rogue.content.library import Content
from narrative_rogue.content.models import (
    SLOT_NAMES,
    Challenge,
    Id,
    Requirement,
    SlotName,
    Variant,
)

# The loadout's limits.
MAX_FORWARD = 3
MAX_ITEMS_PER_MEMBER = 2

# A member holding this many unscarred wounds is Lost: assembly refuses a Lost member, and after
# an encounter `arbiter.consequences.members_lost` applies the same count to held plus new wounds.
WOUNDS_TO_LOSE = 2


class _Setup(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RolledParts(_Setup):
    """The variant id rolled for each slot of the challenge."""

    asks: Id
    forbids: Id
    third: Id

    def of(self, slot: SlotName) -> str:
        match slot:
            case "asks":
                return self.asks
            case "forbids":
                return self.forbids
            case "third":
                return self.third


class RosterEntry(_Setup):
    """A living crew member: unscarred wound card ids, scar trait ids, and whether they worked a
    camp job last night (weary)."""

    member: Id
    wounds: tuple[Id, ...] = ()
    scars: tuple[Id, ...] = ()
    weary: bool = False


class ForwardPick(_Setup):
    """A member stepping forward, with a stance and the items they carry."""

    member: Id
    stance: Id
    items: tuple[Id, ...] = ()


class Loadout(_Setup):
    forward: tuple[ForwardPick, ...]
    rite: Id | None = None
    customs: tuple[Id, ...] = ()


class Beliefs(_Setup):
    """What the crew hold true going in: clue ids, rumour ids and the slots scouted face-up."""

    clues: tuple[Id, ...] = ()
    rumours: tuple[Id, ...] = ()
    scouted: tuple[SlotName, ...] = ()


class EncounterSetup(_Setup):
    """One encounter as the game selected it. The hook's subject is the roster member the hook is
    about: the one who has its trait (a crew trait or a scar), holds its wound unscarred, or
    carries its item in this loadout. A `nobody` hook has no subject."""

    challenge: Id
    rolled: RolledParts
    conditions: tuple[Id, ...] = ()
    hook: Id | None = None
    hook_subject: Id | None = None
    roster: tuple[RosterEntry, ...]
    beliefs: Beliefs = Beliefs()
    loadout: Loadout


class SetupError(ValueError):
    """A setup that contradicts the content or the loadout rules, with every problem found."""

    def __init__(self, problems: Sequence[str]) -> None:
        self.problems = tuple(problems)
        listed = "\n".join(f"  {problem}" for problem in self.problems)
        super().__init__(f"{len(self.problems)} problem(s) in the encounter setup:\n{listed}")


def slot_variants(challenge: Challenge, slot: SlotName) -> tuple[Variant, ...]:
    match slot:
        case "asks":
            return challenge.asks.variants
        case "forbids":
            return challenge.forbids.variants
        case "third":
            return challenge.third.variants


def variant_slot(challenge: Challenge, variant_id: str) -> SlotName | None:
    """The slot of `challenge` that holds the variant, or None if none does."""
    for slot in SLOT_NAMES:
        if any(variant.id == variant_id for variant in slot_variants(challenge, slot)):
            return slot
    return None


def find_setup_problems(content: Content, setup: EncounterSetup) -> list[str]:
    """Every way `setup` contradicts `content` or the loadout rules, one line each. Checks that
    need the challenge are skipped when its id is unknown, so one bad id is one problem."""
    problems: list[str] = []
    challenge = content.challenges.get(setup.challenge)
    if challenge is None:
        problems.append(f"unknown challenge {setup.challenge!r}")
    else:
        problems += _rolled_problems(setup, challenge)
        problems += _hook_problems(content, setup, challenge)
        problems += _belief_problems(content, setup, challenge)
    problems += _condition_problems(content, setup)
    problems += _roster_problems(content, setup)
    problems += _loadout_problems(content, setup)
    return problems


def _rolled_problems(setup: EncounterSetup, challenge: Challenge) -> Iterator[str]:
    for slot in SLOT_NAMES:
        variant_id = setup.rolled.of(slot)
        if variant_slot(challenge, variant_id) != slot:
            yield f"{variant_id!r} is not a variant of the {slot} slot of {challenge.id!r}"


def _condition_problems(content: Content, setup: EncounterSetup) -> Iterator[str]:
    by_family: dict[str, list[str]] = {}
    for condition_id in setup.conditions:
        condition = content.conditions.get(condition_id)
        if condition is None:
            yield f"unknown condition {condition_id!r}"
        else:
            by_family.setdefault(condition.family, []).append(condition_id)
    for family, ids in by_family.items():
        if len(ids) > 1:
            yield f"at most one condition per family, but the {family} family has {ids}"


def _hook_problems(content: Content, setup: EncounterSetup, challenge: Challenge) -> Iterator[str]:
    subject = setup.hook_subject
    if setup.hook is None:
        if subject is not None:
            yield f"a hook subject ({subject!r}) is given without a hook"
        return
    hook = content.hooks.get(setup.hook)
    if hook is None or content.owner_of(hook.id) != challenge.id:
        yield f"{setup.hook!r} is not a hook of {challenge.id!r}"
        return
    if hook.requirement == "nobody":
        if subject is not None:
            yield f"the hook {hook.id!r} requires nobody, so it takes no subject ({subject!r})"
        return
    if subject is None:
        yield (
            f"the hook {hook.id!r} requires a {hook.requirement}; name the member who has it as "
            f"its subject"
        )
        return
    entry = next((entry for entry in setup.roster if entry.member == subject), None)
    if entry is None:
        yield f"the hook subject {subject!r} is not in the roster"
        return
    if not _meets(content, setup, entry, hook.requirement, hook.required_id):
        yield (
            f"the hook subject {subject!r} lacks the {hook.requirement} {hook.required_id!r} "
            f"that the hook {hook.id!r} requires"
        )


def hook_subjects(content: Content, setup: EncounterSetup, hook_id: str) -> tuple[str, ...]:
    """The roster members who meet the hook's requirement in this setup, in roster order: those
    with its trait or scar, those holding its wound unscarred, or the forward members carrying
    its item in this loadout. Empty for a `nobody` hook, which takes no subject. The setup's own
    hook is ignored, so a run can choose one from these."""
    hook = content.hooks[hook_id]
    if hook.requirement == "nobody":
        return ()
    return tuple(
        entry.member
        for entry in setup.roster
        if _meets(content, setup, entry, hook.requirement, hook.required_id)
    )


def _meets(
    content: Content,
    setup: EncounterSetup,
    entry: RosterEntry,
    requirement: Requirement,
    required_id: str | None,
) -> bool:
    """Whether a roster member has what a hook requires: a trait of theirs or a scar they carry,
    a wound they hold unscarred, or an item they carry in this loadout."""
    match requirement:
        case "trait":
            member = content.crew.get(entry.member)
            traits = {trait.id for trait in member.traits} if member else set[str]()
            return required_id in traits | set(entry.scars)
        case "wound":
            return required_id in entry.wounds
        case "item":
            return any(
                pick.member == entry.member and required_id in pick.items
                for pick in setup.loadout.forward
            )
        case "nobody":
            return True


def _belief_problems(
    content: Content, setup: EncounterSetup, challenge: Challenge
) -> Iterator[str]:
    for clue_id in setup.beliefs.clues:
        variant_id = content.owner_of(clue_id) if clue_id in content.clues else None
        if variant_id is None or variant_slot(challenge, variant_id) is None:
            yield f"{clue_id!r} is not a clue of {challenge.id!r}"
    for rumour_id in setup.beliefs.rumours:
        if rumour_id not in content.rumours or content.owner_of(rumour_id) != challenge.id:
            yield f"{rumour_id!r} is not a rumour of {challenge.id!r}"


def _roster_problems(content: Content, setup: EncounterSetup) -> Iterator[str]:
    scars = {card.scar.id for card in content.wound_cards.values()}
    for member_id in _repeated(entry.member for entry in setup.roster):
        yield f"{member_id!r} is listed twice in the roster"
    for entry in setup.roster:
        if entry.member not in content.crew:
            yield f"{entry.member!r} is not a crew member"
        for wound_id in entry.wounds:
            if wound_id not in content.wound_cards:
                yield f"unknown wound card {wound_id!r} held by {entry.member!r}"
        for scar_id in entry.scars:
            if scar_id not in scars:
                yield f"{scar_id!r}, carried by {entry.member!r}, is not a wound card's scar"
        if len(entry.wounds) >= WOUNDS_TO_LOSE:
            yield (
                f"{entry.member!r} holds {len(entry.wounds)} unscarred wounds and is already Lost"
            )


def _loadout_problems(content: Content, setup: EncounterSetup) -> Iterator[str]:
    loadout = setup.loadout
    if not loadout.forward:
        yield f"nobody steps forward; 1 to {MAX_FORWARD} members must"
    elif len(loadout.forward) > MAX_FORWARD:
        yield f"{len(loadout.forward)} members step forward; at most {MAX_FORWARD} may"
    roster = {entry.member for entry in setup.roster}
    for member_id in _repeated(pick.member for pick in loadout.forward):
        yield f"{member_id!r} steps forward twice"
    for pick in loadout.forward:
        if pick.member not in roster:
            yield f"{pick.member!r} steps forward but is not in the roster"
        if pick.stance not in content.stances:
            yield f"unknown stance {pick.stance!r} for {pick.member!r}"
        if len(pick.items) > MAX_ITEMS_PER_MEMBER:
            yield (
                f"{pick.member!r} carries {len(pick.items)} items; at most "
                f"{MAX_ITEMS_PER_MEMBER} per member"
            )
        for item_id in pick.items:
            if item_id not in content.items:
                yield f"unknown item {item_id!r} carried by {pick.member!r}"
    for item_id in _repeated(item for pick in loadout.forward for item in pick.items):
        yield f"the item {item_id!r} is committed twice; an item id goes once per encounter"
    if loadout.rite is not None and loadout.rite not in content.rites:
        yield f"unknown rite {loadout.rite!r}"
    for custom_id in loadout.customs:
        if custom_id not in content.customs:
            yield f"unknown custom {custom_id!r}"
    for custom_id in _repeated(loadout.customs):
        yield f"the custom {custom_id!r} is sworn twice"


def _repeated(ids: Iterable[str]) -> list[str]:
    """The ids that occur more than once, each named once."""
    return [item for item, count in Counter(ids).items() if count > 1]
