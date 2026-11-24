"""Turns a setup into the self-contained encounter the arbiter sees, refusing inconsistent setups.

The `Encounter` holds every fact, list and menu that the prompt, `enforce` and `consequences`
need, so none of them goes back to the content. It holds only the rolled variants: the non-rolled
ones, the hooks not chosen and the rumours not held never get in, so they cannot reach a prompt.
A belief's truth comes from the roll (ADR-0004), and so does the consequence list: the
challenge's core entries, then the rolled variants' own, never a variant's that was not rolled.
Each active condition brings the challenge's note for that one condition.
"""

from collections.abc import Callable, Iterable, Mapping
from typing import Literal

from pydantic import BaseModel, ConfigDict

from narrative_rogue.arbiter.setup import (
    EncounterSetup,
    SetupError,
    find_setup_problems,
    slot_variants,
)
from narrative_rogue.content.library import Content
from narrative_rogue.content.models import (
    SLOT_NAMES,
    Challenge,
    ChallengeKind,
    Condition,
    ConsequenceEntry,
    CrewMember,
    Custom,
    Hook,
    Item,
    Picture,
    Rite,
    SlotName,
    Stance,
    Trait,
    Variant,
    WoundCard,
)

__all__ = [
    "CREW_ACTOR",
    "SPENT",
    "ActiveCondition",
    "ActiveHook",
    "Belief",
    "ChallengeCore",
    "Encounter",
    "EncounterSetup",
    "ForwardMember",
    "MemberState",
    "MenuPicture",
    "SetupError",
    "assemble_encounter",
]

# The actor id for the caravan as a whole (rites and customs act through it).
CREW_ACTOR = "crew"
# The liability source of a weary member who stepped forward anyway.
SPENT = "spent"

ALL_TURNS: tuple[int, ...] = (1, 2, 3)
REVEAL_TURNS: tuple[int, ...] = (3,)

SHORT_HANDED_NOTE = (
    "Only one member steps forward: they face the threshold alone, with no one beside them to "
    "cover a slip or share the blame."
)


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ChallengeCore(_Frozen):
    """The challenge's fixed core: everything about it that does not depend on the roll, its
    core consequence entries included."""

    id: str
    name: str
    kind: ChallengeKind
    picture: Picture
    opening: str
    signs: tuple[str, ...]
    stakes: str
    consequences: tuple[ConsequenceEntry, ...]
    third_slot_name: str


class ActiveCondition(_Frozen):
    """A condition at this threshold, with the challenge's own note for that condition."""

    condition: Condition
    note: str


class ActiveHook(_Frozen):
    """The run-tied hook, and the roster member it is about (None for a `nobody` hook)."""

    hook: Hook
    subject: str | None


class Belief(_Frozen):
    """Something the crew hold true going in, and whether it is: a clue or rumour is true when
    the variant it points at was rolled; a scouted slot shows its rolled variant's facts and is
    always true. `id` is the clue's or rumour's id, or the scouted variant's id."""

    source: Literal["clue", "rumour", "scouted"]
    id: str
    slot: SlotName
    wording: str
    true: bool


class MemberState(_Frozen):
    """A roster member as they stand at this threshold. Spent is set only for a weary member
    who steps forward."""

    crew: CrewMember
    wounds: tuple[WoundCard, ...]
    scars: tuple[Trait, ...]
    weary: bool
    spent: bool

    @property
    def id(self) -> str:
        return self.crew.id

    @property
    def wound_ids(self) -> tuple[str, ...]:
        """The wound cards held unscarred."""
        return tuple(card.id for card in self.wounds)

    @property
    def scar_ids(self) -> tuple[str, ...]:
        return tuple(scar.id for scar in self.scars)

    @property
    def trait_ids(self) -> tuple[str, ...]:
        """The member's own traits, then the scars they carry (a scar is a trait)."""
        return tuple(trait.id for trait in self.crew.traits) + self.scar_ids


class ForwardMember(MemberState):
    """A member who steps forward, with their stance and the items they carry."""

    stance: Stance
    items: tuple[Item, ...]

    @property
    def item_ids(self) -> frozenset[str]:
        return frozenset(item.id for item in self.items)


class MenuPicture(_Frozen):
    """A picture the arbiter may put on a page, and the turns it is allowed in."""

    id: str
    description: str
    turns: tuple[int, ...]


class Encounter(_Frozen):
    """One encounter, self-contained: the challenge with its rolled variants, the conditions and
    hook, the beliefs held, the crew (forward in loadout order, then the back row in roster
    order), the rite and customs, the picture menu, and the wound cards and items its consequence
    entries name.

    The consequence list itself is read off the challenge's core and the rolled variants
    (`consequences`), so it can never drift from them, even in an encounter built by hand.
    """

    challenge: ChallengeCore
    asks: Variant
    forbids: Variant
    third: Variant
    conditions: tuple[ActiveCondition, ...]
    hook: ActiveHook | None
    beliefs: tuple[Belief, ...]
    forward: tuple[ForwardMember, ...]
    back_row: tuple[MemberState, ...]
    rite: Rite | None
    customs: tuple[Custom, ...]
    notes: tuple[str, ...]
    pictures: tuple[MenuPicture, ...]
    # The wound cards the list's entries lay and the items its `item-gained` entries give, each
    # once, in list order.
    wound_cards: tuple[WoundCard, ...]
    spoils: tuple[Item, ...]

    def rolled(self, slot: SlotName) -> Variant:
        match slot:
            case "asks":
                return self.asks
            case "forbids":
                return self.forbids
            case "third":
                return self.third

    # --- the crew ---------------------------------------------------------------------------

    @property
    def forward_ids(self) -> frozenset[str]:
        return frozenset(member.id for member in self.forward)

    @property
    def short_handed(self) -> bool:
        """One member steps forward alone (no per-member wound cap applies to them)."""
        return len(self.forward) == 1

    def member(self, member_id: str) -> MemberState | None:
        """Any roster member, forward or in the back row."""
        return next(
            (member for member in (*self.forward, *self.back_row) if member.id == member_id),
            None,
        )

    def forward_member(self, member_id: str) -> ForwardMember | None:
        return next((member for member in self.forward if member.id == member_id), None)

    def liability_sources(self, member_id: str) -> frozenset[str]:
        """What can fire as a cost for a forward member: their traits and scars, the wounds they
        hold, and `spent` if they arrived Spent. Empty for anyone not forward."""
        member = self.forward_member(member_id)
        if member is None:
            return frozenset()
        spent = {SPENT} if member.spent else set[str]()
        return frozenset(member.trait_ids) | frozenset(member.wound_ids) | spent

    def holders_of(self, liability_id: str) -> tuple[str, ...]:
        """The forward members, in forward order, whose own trait or scar, or a wound card they
        hold, has this id. `spent` is a state, not something held, so it has no holder."""
        return tuple(
            member.id
            for member in self.forward
            if liability_id in member.trait_ids or liability_id in member.wound_ids
        )

    # --- pieces and actors ----------------------------------------------------------------

    def items_of(self, member_id: str) -> frozenset[str]:
        """The items a forward member carries; empty for anyone else."""
        member = self.forward_member(member_id)
        return member.item_ids if member else frozenset()

    def items_usable_by(self, actor_id: str) -> frozenset[str]:
        """The items an actor may use in a beat: a forward member their own, the crew as a whole
        any a forward member carries, and the challenge (or anyone else) none."""
        if actor_id == CREW_ACTOR:
            return self.carried_item_ids
        return self.items_of(actor_id)

    @property
    def carried_item_ids(self) -> frozenset[str]:
        return frozenset(item for member in self.forward for item in member.item_ids)

    @property
    def committed_piece_ids(self) -> frozenset[str]:
        """The pieces in the committed row: the forward members, the items they carry, the rite
        and the customs."""
        rite = {self.rite.id} if self.rite else set[str]()
        customs = {custom.id for custom in self.customs}
        return self.forward_ids | self.carried_item_ids | rite | customs

    @property
    def actor_ids(self) -> frozenset[str]:
        """Who may act in a beat: a forward member, the challenge, or the crew as a whole."""
        return self.forward_ids | {self.challenge.id, CREW_ACTOR}

    # --- pictures -----------------------------------------------------------------------------

    def picture_allowed(self, picture_id: str, turn: int) -> bool:
        """Whether the picture is on the menu and allowed in `turn` (1-3)."""
        return any(
            picture.id == picture_id and turn in picture.turns for picture in self.pictures
        )

    @property
    def main_plate(self) -> str:
        return self.challenge.picture.id

    def portrait_of(self, member_id: str) -> str | None:
        """A forward member's portrait; None for anyone else, whose portrait is not on the menu."""
        member = self.forward_member(member_id)
        return member.crew.picture.id if member else None

    # --- the consequences a turn may end with ----------------------------------------------

    @property
    def consequences(self) -> tuple[ConsequenceEntry, ...]:
        """The encounter's list: the challenge's core entries, then the rolled asks, forbids and
        third variants' own, in that order."""
        return _consequence_list(self.challenge.consequences, map(self.rolled, SLOT_NAMES))

    def consequence(self, entry_id: str) -> ConsequenceEntry | None:
        """The entry on this encounter's list with this id, or None if the list has none."""
        return next((entry for entry in self.consequences if entry.id == entry_id), None)

    def targets_for(
        self, entry: ConsequenceEntry, spent_on_ask: frozenset[str]
    ) -> frozenset[str]:
        """Every target `entry` may fall on here, the one home of target legality: for a member
        entry the forward members (for `rest` only those who arrived Spent, for `wound` only
        those who do not hold its card already); for an item entry the carried items, except
        those in `spent_on_ask`, which are spent and never a bad consequence; for a caravan
        entry none, since it takes no target."""
        match entry.falls_on:
            case "member":
                return frozenset(
                    member.id for member in self.forward if _may_fall_on(entry, member)
                )
            case "item":
                return self.carried_item_ids - spent_on_ask
            case "caravan":
                return frozenset()


def _may_fall_on(entry: ConsequenceEntry, member: ForwardMember) -> bool:
    """Whether a member entry may fall on this forward member: a rest only on one who arrived
    Spent, a wound only on one who does not hold its card already."""
    match entry.effect:
        case "rest":
            return member.spent
        case "wound":
            return entry.card not in member.wound_ids
        case _:
            return True


def assemble_encounter(content: Content, setup: EncounterSetup) -> Encounter:
    """The encounter `setup` selects, or `SetupError` listing every inconsistency in it."""
    problems = find_setup_problems(content, setup)
    if problems:
        raise SetupError(problems)

    # From here on every id in the setup lands on content of its kind.
    challenge = content.challenges[setup.challenge]
    rolled = {slot: content.variants[setup.rolled.of(slot)] for slot in SLOT_NAMES}
    forward, back_row = _crew(content, setup)
    rite = content.rites[setup.loadout.rite] if setup.loadout.rite else None
    customs = tuple(content.customs[custom_id] for custom_id in setup.loadout.customs)
    rolled_ids = {variant.id for variant in rolled.values()}
    listed = _consequence_list(challenge.consequences, (rolled[slot] for slot in SLOT_NAMES))
    return Encounter(
        challenge=ChallengeCore(
            id=challenge.id,
            name=challenge.name,
            kind=challenge.kind,
            picture=challenge.picture,
            opening=challenge.opening,
            signs=challenge.signs,
            stakes=challenge.stakes,
            consequences=challenge.consequences,
            third_slot_name=challenge.third.name,
        ),
        asks=rolled["asks"],
        forbids=rolled["forbids"],
        third=rolled["third"],
        conditions=tuple(
            ActiveCondition(condition=condition, note=challenge.condition_notes[condition.id])
            for condition in (content.conditions[c] for c in setup.conditions)
        ),
        hook=(
            ActiveHook(hook=content.hooks[setup.hook], subject=setup.hook_subject)
            if setup.hook
            else None
        ),
        beliefs=_beliefs(content, setup, challenge, rolled_ids),
        forward=forward,
        back_row=back_row,
        rite=rite,
        customs=customs,
        notes=(SHORT_HANDED_NOTE,) if len(forward) == 1 else (),
        pictures=_menu(content, challenge, rolled_ids, forward, rite, customs),
        wound_cards=_named(listed, lambda entry: entry.card, content.wound_cards),
        spoils=_named(listed, lambda entry: entry.item, content.items),
    )


def _consequence_list(
    core: Iterable[ConsequenceEntry], rolled: Iterable[Variant]
) -> tuple[ConsequenceEntry, ...]:
    """The core entries, then each rolled variant's own, in the order given."""
    return (*core, *(entry for variant in rolled for entry in variant.consequences))


def _named[T](
    entries: Iterable[ConsequenceEntry],
    reference: Callable[[ConsequenceEntry], str | None],
    pieces: Mapping[str, T],
) -> tuple[T, ...]:
    """The pieces the entries name through `reference`, each once, in the entries' order."""
    ids = dict.fromkeys(named for entry in entries if (named := reference(entry)) is not None)
    return tuple(pieces[piece_id] for piece_id in ids)


def _crew(
    content: Content, setup: EncounterSetup
) -> tuple[tuple[ForwardMember, ...], tuple[MemberState, ...]]:
    """The forward members in loadout order, and the rest of the roster in roster order. A weary
    member who steps forward arrives Spent; a weary one in the back row only rests."""
    entries = {entry.member: entry for entry in setup.roster}

    def wounds(member_id: str) -> tuple[WoundCard, ...]:
        return tuple(content.wound_cards[wound] for wound in entries[member_id].wounds)

    def scars(member_id: str) -> tuple[Trait, ...]:
        return tuple(content.traits[scar] for scar in entries[member_id].scars)

    forward = tuple(
        ForwardMember(
            crew=content.crew[pick.member],
            wounds=wounds(pick.member),
            scars=scars(pick.member),
            weary=entries[pick.member].weary,
            spent=entries[pick.member].weary,
            stance=content.stances[pick.stance],
            items=tuple(content.items[item] for item in pick.items),
        )
        for pick in setup.loadout.forward
    )
    stepping = {pick.member for pick in setup.loadout.forward}
    back_row = tuple(
        MemberState(
            crew=content.crew[entry.member],
            wounds=wounds(entry.member),
            scars=scars(entry.member),
            weary=entry.weary,
            spent=False,
        )
        for entry in setup.roster
        if entry.member not in stepping
    )
    return forward, back_row


def _beliefs(
    content: Content, setup: EncounterSetup, challenge: Challenge, rolled_ids: set[str]
) -> tuple[Belief, ...]:
    """Each held clue and rumour, true when the variant it points at was rolled, then each
    scouted slot showing its rolled variant (ADR-0004)."""
    slot_of: dict[str, SlotName] = {}
    clue_points_at: dict[str, str] = {}
    for slot in SLOT_NAMES:
        for variant in slot_variants(challenge, slot):
            slot_of[variant.id] = slot
            clue_points_at.update((clue.id, variant.id) for clue in variant.clues)

    def pointing(
        source: Literal["clue", "rumour"], belief_id: str, wording: str, variant_id: str
    ) -> Belief:
        return Belief(
            source=source,
            id=belief_id,
            slot=slot_of[variant_id],
            wording=wording,
            true=variant_id in rolled_ids,
        )

    clues = [
        pointing("clue", clue_id, content.clues[clue_id].wording, clue_points_at[clue_id])
        for clue_id in setup.beliefs.clues
    ]
    rumours = [
        pointing("rumour", rumour.id, rumour.wording, rumour.variant)
        for rumour in (content.rumours[rumour_id] for rumour_id in setup.beliefs.rumours)
    ]
    scouted = [
        Belief(source="scouted", id=variant.id, slot=slot, wording=variant.facts, true=True)
        for slot in setup.beliefs.scouted
        for variant in slot_variants(challenge, slot)
        if variant.id in rolled_ids
    ]
    return (*clues, *rumours, *scouted)


def _menu(
    content: Content,
    challenge: Challenge,
    rolled_ids: set[str],
    forward: tuple[ForwardMember, ...],
    rite: Rite | None,
    customs: tuple[Custom, ...],
) -> tuple[MenuPicture, ...]:
    """The pictures this encounter may show: the main plate, the rolled variants' vignettes
    (turn 3 only), the shared mood plates, the forward members' portraits, their items, the
    rite's scene and the customs' emblems."""
    vignettes = [v.picture for v in challenge.vignettes if v.variant in rolled_ids]
    anytime = [
        *(mood.picture for mood in content.moods.values()),
        *(member.crew.picture for member in forward),
        *(item.picture for member in forward for item in member.items),
        *([rite.picture] if rite else []),
        *(custom.picture for custom in customs),
    ]
    entries: list[tuple[Picture, tuple[int, ...]]] = [
        (challenge.picture, ALL_TURNS),
        *((picture, REVEAL_TURNS) for picture in vignettes),
        *((picture, ALL_TURNS) for picture in anytime),
    ]
    return tuple(
        MenuPicture(id=picture.id, description=picture.description, turns=turns)
        for picture, turns in entries
    )
