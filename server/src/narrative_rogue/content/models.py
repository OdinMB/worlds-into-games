"""The shape of every kind of game content, as strict models read from a setting's YAML.

Field validation only: ids are kebab-case, counts are what the challenge model sets, each picture
sits in its kind's namespace, each consequence entry fits its effect's rule in `EFFECTS` and the
ask it needs fits its severity, and grave entries sit only on forbids variants. Whether ids are
unique, references land and condition notes match the conditions is checked over the whole
setting by `content.checks`.
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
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


# --- consequences: what a turn of an encounter can end with ------------------------------------

Severity = Literal["good", "bad", "grave"]
Effect = Literal[
    "rest",
    "scout",
    "item-gained",
    "tend-waived",
    "camp-job-gained",
    "item-lost",
    "camp-job-lost",
    "wound",
    "lost",
]
# What an effect falls on: a forward member, a carried item, or the caravan as a whole.
FallsOn = Literal["member", "item", "caravan"]
# Where the encounter's ask must stand for an entry to be earned, which the server checks against
# the turns' recorded ask (arbiter.consequences): `met` for a good earned only once the ask is met,
# on a turn whose ask is met (or moved back from a picked last turn whose ask is met: the rule in
# arbiter.consequences); `unmet-at-end` for the bad price of the ask still unmet by the end,
# on a turn whose ask is unmet and with the last turn's unmet too; `met-this-turn` for a grave
# whose crossing needs what meeting the ask brings (the well's water), on a turn whose own
# recorded ask is met, with no moved-back exception (ADR-0010).
AskNeed = Literal["met", "unmet-at-end", "met-this-turn"]
_ASK_SEVERITY: Mapping[AskNeed, Severity] = MappingProxyType(
    {"met": "good", "unmet-at-end": "bad", "met-this-turn": "grave"}
)


@dataclass(frozen=True)
class EffectRule:
    """What one effect allows and needs: the severities an entry with it may have, what it falls
    on, and the reference the entry must name (a wound card or an item), if any."""

    severities: frozenset[Severity]
    falls_on: FallsOn
    needs: Literal["card", "item"] | None = None


# The closed table of effects, which the server applies. A new effect is a row here, plus its
# handling wherever effects are read by name: today `Encounter.targets_for`'s member restrictions,
# the prompt's `_falls_on` wording, `PickStanding`'s `refusal` and `keep` (arbiter.consequences)
# and `items_gone` (arbiter.inventory); later the run engine.
EFFECTS: Mapping[Effect, EffectRule] = MappingProxyType(
    {
        "rest": EffectRule(frozenset({"good"}), "member"),
        "scout": EffectRule(frozenset({"good"}), "caravan"),
        "item-gained": EffectRule(frozenset({"good"}), "caravan", needs="item"),
        "tend-waived": EffectRule(frozenset({"good"}), "caravan"),
        "camp-job-gained": EffectRule(frozenset({"good"}), "caravan"),
        "item-lost": EffectRule(frozenset({"bad"}), "item"),
        "camp-job-lost": EffectRule(frozenset({"bad"}), "caravan"),
        "wound": EffectRule(frozenset({"bad", "grave"}), "member", needs="card"),
        "lost": EffectRule(frozenset({"grave"}), "member"),
    }
)


class ConsequenceEntry(_Strict):
    """One way a turn of an encounter can end: the story words the player sees (`name`), what in
    the scene earns it, for the arbiter (`when`), and an effect from `EFFECTS` the server applies,
    with the wound card or item that effect needs. `ask`, when set, is where the encounter's ask
    must stand for the entry to be earned (`AskNeed`); a good it sets needs the ask met, a bad
    it sets is the price of the ask unmet at the end, and a grave it sets needs the ask met on its
    own turn."""

    id: Id
    severity: Severity
    effect: Effect
    name: Text
    when: Text
    card: Id | None = None
    item: Id | None = None
    ask: AskNeed | None = None

    @model_validator(mode="after")
    def _fits_its_effect(self) -> Self:
        rule = EFFECTS[self.effect]
        if self.severity not in rule.severities:
            allowed = " or ".join(sorted(rule.severities))
            raise ValueError(f"a '{self.effect}' entry is {allowed}, never {self.severity}")
        for field, named in (("card", self.card), ("item", self.item)):
            if rule.needs == field and named is None:
                raise ValueError(f"a '{self.effect}' entry needs the {field} it names")
            if rule.needs != field and named is not None:
                raise ValueError(f"a '{self.effect}' entry names no {field}")
        return self

    @model_validator(mode="after")
    def _ask_fits_its_severity(self) -> Self:
        if self.ask is not None and _ASK_SEVERITY[self.ask] != self.severity:
            raise ValueError(
                f"an entry with ask '{self.ask}' is {_ASK_SEVERITY[self.ask]}, never "
                f"{self.severity}"
            )
        return self

    @property
    def falls_on(self) -> FallsOn:
        """What the entry's effect falls on: a forward member, a carried item, or the caravan."""
        return EFFECTS[self.effect].falls_on


# --- challenges ----------------------------------------------------------------------------------


class Clue(_Strict):
    """A reading that speaks to one variant: true when that variant was rolled."""

    id: Id
    wording: Text


class Variant(_Strict):
    """One authored answer to a slot, written as facts plus one line of why, and the consequence
    entries it adds to the encounter's list when it is rolled."""

    id: Id
    facts: Text
    why: Text
    clues: Annotated[tuple[Clue, ...], _count(1, 2)]
    consequences: tuple[ConsequenceEntry, ...] = ()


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
    scars that tended wounds become are both traits.

    `cost_needs` names the items a cost acts through, when it needs a thing (Iron-Faith puts iron
    on things): only with one of them carried by a forward member can the cost cross what a
    challenge forbids, and so bring a grave consequence (`arbiter.cost_means`). Empty for a cost
    that needs no thing."""

    id: Id
    name: Text
    gift: Text
    cost: Text
    cost_needs: tuple[Id, ...] = ()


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


# Only a cost that crosses the rolled forbids can bring a grave consequence, so each forbids
# variant carries exactly one grave entry and no other part of a challenge carries any. These sit
# on the challenge's fields, not on the whole challenge, so a refusal names the part.


def _without_grave(entries: Iterable[ConsequenceEntry]) -> None:
    graves = [entry.id for entry in entries if entry.severity == "grave"]
    if graves:
        raise ValueError(
            f"only a forbids variant carries a grave consequence, but {', '.join(graves)} "
            f"{'is' if len(graves) == 1 else 'are'} grave"
        )


def _core_without_grave(entries: tuple[ConsequenceEntry, ...]) -> tuple[ConsequenceEntry, ...]:
    _without_grave(entries)
    return entries


def _variants_without_grave[S: Slot](slot: S) -> S:
    _without_grave(entry for variant in slot.variants for entry in variant.consequences)
    return slot


def _one_grave_per_variant(slot: Slot) -> Slot:
    counts = {
        variant.id: sum(entry.severity == "grave" for entry in variant.consequences)
        for variant in slot.variants
    }
    wrong = [f"{variant_id} has {count}" for variant_id, count in counts.items() if count != 1]
    if wrong:
        raise ValueError(
            f"each forbids variant carries exactly one grave consequence, but {'; '.join(wrong)}"
        )
    return slot


class Challenge(_Strict):
    """A threshold's fixed core with its core consequence entries, its three slots of variants,
    and what ties it to a run. `stakes` is story framing only: the entries say what happens."""

    id: Id
    name: Text
    kind: ChallengeKind
    picture: ChallengePicture
    opening: Text
    signs: Annotated[tuple[Text, ...], _count(2, 3)]
    stakes: Text
    consequences: Annotated[
        tuple[ConsequenceEntry, ...], _count(1, None), AfterValidator(_core_without_grave)
    ]
    asks: Annotated[Slot, AfterValidator(_variants_without_grave)]
    forbids: Annotated[Slot, AfterValidator(_one_grave_per_variant)]
    third: Annotated[ThirdSlot, AfterValidator(_variants_without_grave)]
    condition_notes: dict[Id, Text]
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


# --- the world around the threshold -------------------------------------------------------------


class Condition(_Strict):
    """Weather, hour or state at a threshold; each challenge has one note per condition, keyed by
    the condition's id."""

    id: Id
    family: ConditionFamily
    name: Text
    description: Text


class MoodPlate(_Strict):
    """A shared plate from the mood library, available to any encounter."""

    id: Id
    picture: MoodPicture


Piece = (
    Challenge
    | Variant
    | Clue
    | ConsequenceEntry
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
    | Condition
    | MoodPlate
)
"""Anything with a content id."""
