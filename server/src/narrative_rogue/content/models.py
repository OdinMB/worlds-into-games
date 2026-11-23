"""The shape of every kind of game content, as strict models read from a setting's YAML.

Field validation only: ids are kebab-case, counts are what the challenge model sets, and each
picture sits in its kind's namespace. Whether ids are unique and references land is checked over
the whole setting by `content.checks`.
"""

import re
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

_KEBAB = r"[a-z0-9]+(?:-[a-z0-9]+)*"

# A content id: kebab-case, and unique across every kind of content in a setting (ADR-0003). The
# arbiter cites pieces by these bare ids.
Id = Annotated[str, StringConstraints(pattern=rf"^{_KEBAB}$")]

# Any line or paragraph of content text; surrounding whitespace (a YAML block's trailing newline)
# is dropped, and it may not be empty.
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

ChallengeKind = Literal["being", "group", "place", "hazard", "situation", "rite", "phenomenon"]
ConditionFamily = Literal["weather", "hour", "state"]
CONDITION_FAMILIES: tuple[ConditionFamily, ...] = ("weather", "hour", "state")
SlotName = Literal["asks", "forbids", "third"]
SLOT_NAMES: tuple[SlotName, ...] = ("asks", "forbids", "third")
Requirement = Literal["trait", "item", "wound", "nobody"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Picture(_Strict):
    """A fixed illustration: its id in the picture namespace, and one line saying what it shows.
    The pictures themselves do not exist yet."""

    id: str
    description: Text


def _picture_in(shape: str) -> AfterValidator:
    """Accepts a picture whose id has `shape`, where `<id>` stands for any kebab-case id."""
    pattern = re.compile(shape.replace(".", r"\.").replace("<id>", _KEBAB))

    def check(picture: Picture) -> Picture:
        if not pattern.fullmatch(picture.id):
            raise ValueError(f"picture id {picture.id!r} must have the shape {shape}")
        return picture

    return AfterValidator(check)


ChallengePicture = Annotated[Picture, _picture_in("challenge.<id>.main")]
VignettePicture = Annotated[Picture, _picture_in("vignette.<id>")]
CrewPicture = Annotated[Picture, _picture_in("crew.<id>")]
ItemPicture = Annotated[Picture, _picture_in("item.<id>")]
RitePicture = Annotated[Picture, _picture_in("rite.<id>")]
CustomPicture = Annotated[Picture, _picture_in("custom.<id>")]
MoodPicture = Annotated[Picture, _picture_in("mood.<id>")]


def _count(low: int, high: int | None) -> AfterValidator:
    """Accepts a tuple of `low` to `high` items (no upper limit for None).

    An after-validator, so it runs only once every item validated: a broken item is reported
    once, not again as a tuple one item short (which `Field(min_length=...)` would add).
    """

    def check(items: tuple[object, ...]) -> tuple[object, ...]:
        if low <= len(items) and (high is None or len(items) <= high):
            return items
        if high == low:
            wanted = f"exactly {low}"
        elif high is None:
            wanted = f"at least {low}"
        else:
            wanted = f"{low} to {high}"
        raise ValueError(f"needs {wanted} entries, not {len(items)}")

    return AfterValidator(check)


def _every_family(notes: dict[ConditionFamily, str]) -> dict[ConditionFamily, str]:
    missing = [family for family in CONDITION_FAMILIES if family not in notes]
    if missing:
        raise ValueError(f"needs one note per condition family; missing: {', '.join(missing)}")
    return notes


# --- challenges ----------------------------------------------------------------------------------


class Clue(_Strict):
    """A reading that speaks to one variant: true when that variant was rolled."""

    id: Id
    wording: Text


class Variant(_Strict):
    """One authored answer to a slot, written as facts plus one line of why."""

    id: Id
    facts: Text
    why: Text
    clues: Annotated[tuple[Clue, ...], _count(1, 2)]


class Slot(_Strict):
    """A part of a challenge with three variants, one of which is rolled per run."""

    variants: Annotated[tuple[Variant, ...], _count(3, 3)]


class ThirdSlot(Slot):
    """The slot particular to one challenge, named by the challenge ("what the song is for")."""

    name: Text


class Hook(_Strict):
    """A run-tied line that holds when a crew member has the required trait, item or wound, or,
    for `nobody`, as the fallback when no other hook holds."""

    id: Id
    requirement: Requirement
    required_id: Id | None = None
    line: Text

    @model_validator(mode="after")
    def _names_what_it_requires(self) -> Self:
        if self.requirement == "nobody" and self.required_id is not None:
            raise ValueError("a 'nobody' hook requires nothing, so it takes no required_id")
        if self.requirement != "nobody" and self.required_id is None:
            raise ValueError(f"a '{self.requirement}' hook needs the required_id it holds for")
        return self


class Rumour(_Strict):
    """Hearsay pointing at one variant of its challenge; false when another variant was rolled."""

    id: Id
    wording: Text
    variant: Id


class Trait(_Strict):
    """A two-sided trait: what it gives, and what it costs when it fires. Crew traits and the
    scars that tended wounds become are both traits."""

    id: Id
    name: Text
    gift: Text
    cost: Text


class WoundCard(_Strict):
    """A named wound with only a cost, read like a trait cost; tending turns it into its scar."""

    id: Id
    name: Text
    cost: Text
    scar: Trait


class Vignette(_Strict):
    """A small reveal picture for one striking variant, shown only in turn 3."""

    id: Id
    variant: Id
    picture: VignettePicture


class Challenge(_Strict):
    """A threshold's fixed core, its three slots of variants, and what ties it to a run."""

    id: Id
    name: Text
    kind: ChallengeKind
    picture: ChallengePicture
    opening: Text
    signs: Annotated[tuple[Text, ...], _count(2, 3)]
    stakes: Text
    success_gives: Text
    asks: Slot
    forbids: Slot
    third: ThirdSlot
    condition_notes: Annotated[dict[ConditionFamily, Text], AfterValidator(_every_family)]
    hooks: Annotated[tuple[Hook, ...], _count(1, None)]
    rumours: tuple[Rumour, ...] = ()
    wound_cards: Annotated[tuple[WoundCard, ...], _count(2, 2)]
    vignettes: Annotated[tuple[Vignette, ...], _count(0, 3)] = ()


# --- the crew and the loadout --------------------------------------------------------------------


class Tie(_Strict):
    """A bond or grudge: the other crew member, and the line that explains it."""

    member: Id
    line: Text


class CrewMember(_Strict):
    id: Id
    name: Text
    old_trade: Text
    traits: Annotated[tuple[Trait, ...], _count(2, 3)]
    history: Text
    bonds: tuple[Tie, ...] = ()
    grudges: tuple[Tie, ...] = ()
    picture: CrewPicture


class Item(_Strict):
    id: Id
    name: Text
    description: Text
    picture: ItemPicture


class Rite(_Strict):
    """A prep ritual the crew perform before the threshold."""

    id: Id
    name: Text
    description: Text
    picture: RitePicture


class Custom(_Strict):
    """A standing rule the crew have sworn, binding in every scene; its name is the vow."""

    id: Id
    name: Text
    description: Text
    picture: CustomPicture


class Stance(_Strict):
    id: Id
    name: Text
    description: Text


# --- what the arbiter may hand out, and the world around the threshold --------------------------


class ConsequenceKind(_Strict):
    """A kind of harm the arbiter may hand a forward member, with the harm steps it costs and
    what it names: a wound card or a carried item."""

    id: Id
    name: Text
    description: Text
    steps: int = Field(ge=1)
    takes: Literal["wound-card", "item"]


class Condition(_Strict):
    """Weather, hour or state at a threshold; each challenge has one note per family."""

    id: Id
    family: ConditionFamily
    name: Text
    description: Text


class MoodPlate(_Strict):
    """A shared plate from the mood library, available to any encounter."""

    id: Id
    picture: MoodPicture


class ConsequencesFile(_Strict):
    """`consequences.yaml`: the consequence kinds and the generic wound cards."""

    kinds: Annotated[tuple[ConsequenceKind, ...], _count(1, None)]
    wound_cards: tuple[WoundCard, ...]


Piece = (
    Challenge
    | Variant
    | Clue
    | Hook
    | Rumour
    | Vignette
    | WoundCard
    | Trait
    | CrewMember
    | Item
    | Rite
    | Custom
    | Stance
    | ConsequenceKind
    | Condition
    | MoodPlate
)
"""Anything with a content id."""
