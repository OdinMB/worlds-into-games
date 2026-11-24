"""The arbiter's prompt: the fixed system prompt, the per-encounter user message, and their version.

Written for GPT-6 Luna through the Responses API (the prompting-gpt5 skill): everything fixed sits
in the system prompt, so OpenAI's automatic prefix cache serves it on every call after the
first, and the user message holds only the encounter. XML tags mark the data's boundaries, the
rules are one flat list, and the output's shape lives in the bound schema (`arbiter.episode`),
whose descriptions say what each field holds; this prompt says how the fields work together.

The user message carries fixed game content and the player's slot choices only, never text a
player typed, and only the rolled variants, since the `Encounter` holds no others.
"""

import hashlib
import json
from collections.abc import Iterable

from narrative_rogue.arbiter.encounter import (
    ALL_TURNS,
    SPENT,
    Encounter,
    ForwardMember,
    MenuPicture,
)
from narrative_rogue.arbiter.episode import Episode
from narrative_rogue.arbiter.prompt_example import EXAMPLE_ENCOUNTER, EXAMPLE_EPISODE
from narrative_rogue.content.models import ConsequenceKind, SlotName, Trait

__all__ = [
    "FALSE_BELIEF_MARK",
    "GRADE_SCALE",
    "JUDGING_RULES",
    "PROMPT_VERSION",
    "SYSTEM_PROMPT",
    "WORLD",
    "render_encounter",
]

# How a false belief is marked in the user message; the system prompt explains the mark.
FALSE_BELIEF_MARK = "false; known to you only"


# --- the user message -----------------------------------------------------------------------------


def render_encounter(encounter: Encounter) -> str:
    """The user message for one encounter: everything the arbiter may know about it, in
    XML-tagged sections."""
    sections = (
        _challenge(encounter),
        _rolled_truth(encounter),
        _conditions(encounter),
        _hook(encounter),
        _beliefs(encounter),
        _forward(encounter),
        _back_row(encounter),
        _rite(encounter),
        _customs(encounter),
        _notes(encounter),
        _picture_menu(encounter),
        _consequence_kinds(encounter),
        _wound_cards(encounter),
    )
    return "\n".join(("<encounter>", *sections, "</encounter>"))


def _tagged(tag: str, lines: Iterable[str], attributes: str = "") -> str:
    body = list(lines) or ["none"]
    return "\n".join((f"<{tag}{attributes}>", *body, f"</{tag}>"))


def _challenge(encounter: Encounter) -> str:
    core = encounter.challenge
    return _tagged(
        "challenge",
        (
            f"{core.name}, a {core.kind}.",
            f"Opening: {core.opening}",
            "Always true:",
            *(f"- {sign}" for sign in core.signs),
            f"Stakes: {core.stakes}",
            f"Success gives: {core.success_gives}",
        ),
        f' id="{core.id}"',
    )


def _slot_label(encounter: Encounter, slot: SlotName) -> str:
    match slot:
        case "asks":
            return "what it asks"
        case "forbids":
            return "what it forbids"
        case "third":
            name = encounter.challenge.third_slot_name
            return name[:1].lower() + name[1:]


def _rolled_truth(encounter: Encounter) -> str:
    lines = ["How this threshold truly is this time, known to you only."]
    for slot in ("asks", "forbids", "third"):
        variant = encounter.rolled(slot)
        label = _slot_label(encounter, slot)
        lines.append(f"- {label[:1].upper()}{label[1:]}: {variant.facts} Why: {variant.why}")
    return _tagged("rolled_truth", lines)


def _conditions(encounter: Encounter) -> str:
    return _tagged(
        "conditions",
        (
            f"- {active.condition.name} ({active.condition.family}): "
            f"{active.condition.description} Here: {active.note}"
            for active in encounter.conditions
        ),
    )


def _hook(encounter: Encounter) -> str:
    active = encounter.hook
    if active is None:
        return _tagged("hook", ())
    subject = encounter.member(active.subject) if active.subject else None
    about = f" (This is about {subject.crew.name}.)" if subject else ""
    return _tagged("hook", (f"{active.hook.line}{about}",))


def _beliefs(encounter: Encounter) -> str:
    lines = ["What the crew believe going in:"]
    for belief in encounter.beliefs:
        label = _slot_label(encounter, belief.slot)
        match belief.source:
            case "clue":
                lead = f"A clue about {label}"
            case "rumour":
                lead = f"A rumour about {label}"
            case "scouted":
                lead = f"Scouted, {label}"
        mark = "" if belief.true else f" ({FALSE_BELIEF_MARK})"
        lines.append(f'- {lead}: "{belief.wording}"{mark}')
    return _tagged("beliefs", lines if encounter.beliefs else ())


def _trait(trait: Trait) -> str:
    return f"- {trait.id}, {trait.name}. Gift: {trait.gift} Cost: {trait.cost}"


def _member(member: ForwardMember) -> str:
    crew = member.crew
    lines = [
        f"{crew.name}, once a {crew.old_trade}. Stance: {member.stance.name} "
        f"({member.stance.description}).",
    ]
    if member.spent:
        lines.append(
            f"Spent: weary from last night's camp job, they stepped forward anyway. Its source "
            f"id is `{SPENT}`."
        )
    lines += ["Traits:", *(_trait(trait) for trait in crew.traits)]
    if member.scars:
        lines += ["Scars:", *(_trait(scar) for scar in member.scars)]
    if member.wounds:
        lines += [
            "Wounds held:",
            *(f"- {card.id}, {card.name}. Cost: {card.cost}" for card in member.wounds),
        ]
    items = [f"- {item.id}, {item.name}: {item.description}" for item in member.items]
    lines += ["Carries:", *(items or ["nothing"])]
    return _tagged("member", lines, f' id="{member.id}"')


def _forward(encounter: Encounter) -> str:
    return _tagged("forward", (_member(member) for member in encounter.forward))


def _back_row(encounter: Encounter) -> str:
    names = ", ".join(member.crew.name for member in encounter.back_row)
    return _tagged("back_row", (f"Stayed behind: {names}.",) if names else ())


def _rite(encounter: Encounter) -> str:
    rite = encounter.rite
    if rite is None:
        return _tagged("rite", ())
    return _tagged("rite", (f"{rite.name}: {rite.description}",), f' id="{rite.id}"')


def _customs(encounter: Encounter) -> str:
    return _tagged(
        "customs",
        (f'- {custom.id}, "{custom.name}": {custom.description}' for custom in encounter.customs),
    )


def _notes(encounter: Encounter) -> str:
    return _tagged("notes", (f"- {note}" for note in encounter.notes))


def _turns(picture: MenuPicture) -> str:
    if picture.turns == ALL_TURNS:
        return "any turn"
    if len(picture.turns) == 1:
        return f"turn {picture.turns[0]} only"
    return "turns " + ", ".join(str(turn) for turn in picture.turns)


def _picture_menu(encounter: Encounter) -> str:
    return _tagged(
        "picture_menu",
        (
            f"- {picture.id} ({_turns(picture)}): {picture.description}"
            for picture in encounter.pictures
        ),
    )


def _consequence_kinds(encounter: Encounter) -> str:
    def names(kind: ConsequenceKind) -> str:
        match kind.takes:
            case "wound-card":
                return "a wound card from the list"
            case "item":
                return "an item the member carries"

    return _tagged(
        "consequence_kinds",
        (
            f"- {kind.id}, {kind.name}: {kind.description} {kind.steps} harm step(s); "
            f"names {names(kind)}."
            for kind in encounter.consequence_kinds
        ),
    )


def _wound_cards(encounter: Encounter) -> str:
    return _tagged(
        "wound_cards",
        (f"- {card.id}, {card.name}. Cost: {card.cost}" for card in encounter.wound_cards),
    )


# --- the system prompt ----------------------------------------------------------------------------

# The five grades, worst first, one line each, as criteria for the whole encounter. Shared with the
# bake-off's grader, which judges the arbiter's verdicts on the same scale.
# DRAFT for the owner's review: written by the agent after the first paid bake-off (2026-11-23),
# from the owner's decisions "only the loadout acts" and the per-turn harm budget
# (concept/decisions.md), and revised after the second run (2026-11-24: partial asks, and what a
# price is, which JUDGING_RULES defines); the owner has not settled them.
GRADE_SCALE = """\
- catastrophe: a member breaks what the challenge forbids, and the threshold turns on the crew.
- setback: none of what the threshold asks is met and the crew do not get past it, so its \
stakes fall on them.
- mixed: what the threshold asks is met late, only in part or at a price, or the crew get past \
without meeting it.
- success: a committed piece met what the threshold asks, in full and in time, nothing it \
forbids was broken, and the crew paid no price.
- triumph: everything success needs, and the crew's pieces earn more than what success gives."""

# The law every being on the road keeps. Shared with the bake-off's grader.
WORLD = """\
Everyone on this road, seen or unseen, keeps the law of the guest:
- Shared salt is a truce.
- The unseen are bound by the exact words of a promise.
- Hosts expect leave to be asked aloud before anyone camps, pours or digs.
The road is caravan labour, trade and debt. Spirits are only ever "the unseen"."""

# How an encounter is judged: shared with the bake-off's grader, which judges by the same rules.
# What the crew can do and what is in the scene follow the owner's decisions "Only the loadout
# acts" and "A touched weakness always fires" (concept/decisions.md).
JUDGING_RULES = f"""\
- The rolled truth is real. Reason from each part's why.
- The crew do not know the rolled truth; they know only what their beliefs say.
- The crew act only as their pieces and their beliefs lead them. They carry out what they believe \
with whatever committed piece can do it, a trait's gift included, reasoning from what that piece \
can do; the act need not echo the belief's words.
- What the threshold asks is met only when a committed piece does it: a forward member led there \
by a trait, a belief or what their stance plainly does, an item put to use, the rite, or a \
custom. A right move that nothing committed leads to does not happen.
- A stance by itself never asks leave or makes a member say aloud what they want: Bargain asks \
for terms, not leave. The crew ask leave aloud only when their rite or a custom makes them, \
whatever they believe.
- A tool the ask names can be replaced by any committed piece that does its job here, judged by \
the ask's why.
- The crew have only what the forward members carry. The cargo, the caravan's stores and the \
back row's gear are out of reach: there is no other water, salt, food, rope or tool.
- Never add an event, a person or a thing to the scene to make a cost fire or an ask be met.
- A cost fires every time the scene, as the encounter gives it, plainly touches it. A gift helps \
when the scene gives it reason to. A held wound and Spent are costs only.
- What a committed piece gives or uses up to meet the ask, judged by the ask's why (a gift, a \
toll, salt on credit), is no price. A price is a wound, an item lost any other way, or a fired \
cost that delayed or hindered meeting the ask; a fired cost that changes nothing is no price.
- A piece used in a way nobody anticipated works when it makes sense in this scene.
- A piece helps because of what it is and what it does here, never because its words echo the \
challenge's words.
- Judge what each piece would actually do, however grandly it is described.
- A belief marked "{FALSE_BELIEF_MARK}" is wrong: the world does not bend to it.
- Stances, items, the rite and the customs all count. A custom is a vow that binds every forward \
member in every scene, whether it helps or hurts.
- Only a fired cost that made its member break what the challenge forbids can cause a \
catastrophe."""

_INSTRUCTIONS = f"""\
<role>
You are the arbiter of "Who Goes Through", a storybook game. The player is the master of a salt \
caravan on a desert road of thresholds. At each threshold the player has chosen who steps \
forward, how each of them stands, what each carries, the rite the crew performed beforehand and \
the customs the crew have sworn. Then the player only watches. You judge what happens when these \
choices meet this threshold, and you tell it as a storybook episode in three turns, one page per \
beat, each page one line and one or two pictures.
</role>

<world>
{WORLD}
</world>

<rules>
- Judge freely: decide what makes the most narrative sense from this encounter's facts.
{JUDGING_RULES}
- Back-row members stayed behind. They never act, take harm, appear in a picture or speak in the \
debrief.
- A turn's harm follows its outcome: none for success or triumph, at most 1 step for mixed, at \
most 2 steps for setback.
- In a catastrophe turn, only the member whose cost caused it may take harm beyond that turn's \
budget; everyone else keeps a setback's budget.
- Over the encounter, each member takes at most 1 new wound when two or more step forward, and \
the crew at most 2 new wounds, not counting the member who caused a catastrophe.
- A mixed never pays what the challenge gives on success.
- Never narrate a death, and never decide or say who is lost. A wounded member is hurt; the game \
decides the rest.
- Use only the ids this encounter gives, exactly as written.
- If the encounter seems odd or contradictory, judge it as written. Always return an episode.
</rules>

<grades>
Grade the whole encounter by these criteria, worst first:
{GRADE_SCALE}
Grade each turn on the same scale, by how that turn went for the crew.
The game applies the stakes and what success gives from your grade; never hand them out yourself.
</grades>

<harm>
One harm step is one wound card laid on a forward member or one item a forward member carries \
lost. Each consequence names a kind from the consequence list, a forward member, and either a \
wound card from the list or an item that member carries. The server cuts any harm over the \
limits in the rules, so harm you write past them never happens. An item handed over or used up \
to meet the ask is spent, not lost: it goes in judgement.spent_on_ask, never in a consequence, \
and leaves the loadout without costing a harm step.
</harm>

<ids_and_pictures>
- A beat's actor is a forward member's id, the challenge's id, or `crew` for the caravan as a \
whole; the rite and the customs act through `crew`.
- The committed pieces are the forward members, the items they carry, the rite and the customs. \
judgement.pieces and a beat's lights name only these; credit a trait, scar or wound through its \
member's id.
- lights marks the pieces that come into play on that page. Light every piece you judge decisive \
on the page where it acts.
- A beat's item is one its actor carries; `crew` may use any item a forward member carries, and \
the challenge carries none. A beat's target is an actor or a committed piece; an item the \
challenge takes from a member is its target.
- close_up shows a carried item enlarged, on the page where the item that decides the encounter \
does its work.
- A fired liability names a forward member and one of their own sources: a trait or scar id, a \
wound card id they hold, or `spent` for a member who arrived Spent. crosses_forbids is true only \
when the cost made them break what the challenge forbids.
- A catastrophe turn's cause repeats the member and source of a fired liability whose \
crosses_forbids is true. Every other turn's cause is null.
- Pictures come only from the picture menu, in the turns it allows. Give each page one or two: \
the acting member's portrait, the item in play, the challenge's main plate, a mood plate for the \
hour or the weather. Reveal vignettes belong to turn 3 and the aftermath.
</ids_and_pictures>

<story>
- The judgement's three turns and the story's three turns are the same turns: the story shows \
what the judgement decided, harm included.
- Each turn has 1 to 5 beats. Each beat is one page: one actor, one short action, one line.
- Write plain, concrete lines in the voice of a story told at a caravan's fire.
- A turn's title never names a grade.
- The debrief gives each forward member one line in their own voice; they may boast, grumble or \
misremember.
- The deciding lines name what decided the outcome, for the reveal page after the story.
</story>
"""


def _system_prompt() -> str:
    """The instructions, then the worked example: its input rendered exactly as a real user
    message is, and its episode as the schema dumps it."""
    return "\n".join(
        (
            _INSTRUCTIONS,
            "<example>",
            "An example encounter and a good episode for it. Its challenge, crew and items exist "
            "only in this example; never use its ids.",
            "<example_encounter>",
            render_encounter(EXAMPLE_ENCOUNTER),
            "</example_encounter>",
            "<example_episode>",
            EXAMPLE_EPISODE.model_dump_json(),
            "</example_episode>",
            "</example>",
        )
    )


SYSTEM_PROMPT = _system_prompt()


def _version(system_prompt: str, schema: dict[str, object]) -> str:
    """A short hash of what every call shares: the system prompt and the bound schema."""
    shared = system_prompt + json.dumps(schema, sort_keys=True)
    return hashlib.sha256(shared.encode()).hexdigest()[:12]


# Recorded with the model id beside every result, so results from different prompts or schemas
# are never pooled.
PROMPT_VERSION = _version(SYSTEM_PROMPT, Episode.model_json_schema())
