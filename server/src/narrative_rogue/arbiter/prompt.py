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
from narrative_rogue.content.models import AskNeed, ConsequenceEntry, SlotName, Trait

__all__ = [
    "FALSE_BELIEF_MARK",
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
        _consequences(encounter),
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
            f"{core.name}, a {core.kind}. Its actor id is `{core.id}`.",
            f"Opening: {core.opening}",
            "Always true:",
            *(f"- {sign}" for sign in core.signs),
            f"Stakes: {core.stakes}",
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
        # What Spent costs follows the owner's decision "Spent means slow and clumsy"
        # (concept/decisions.md, 2026-11-24): a step late, drops things, no dozing. The wording
        # is the agent's draft, for the owner's review.
        lines.append(
            "Cost: they are slow and clumsy, a step behind the others, and they drop what they "
            "hold. They stay awake."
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


def _falls_on(entry: ConsequenceEntry) -> str:
    """What an entry may fall on, as `Encounter.targets_for` and the once-per-encounter rules
    (`arbiter.consequences`) allow it."""
    match entry.falls_on:
        case "member":
            if entry.effect == "rest":
                return "a forward member who arrived Spent and has not rested yet"
            if entry.effect == "wound":
                return "a forward member who neither holds its card nor took it earlier"
            return "a forward member"
        case "item":
            return "an item a forward member carries, never one spent on the ask or lost already"
        case "caravan":
            return "the caravan; its target is null"


# How the consequence list marks an entry's `ask`, which the judging rules hold a pick to.
_ASK_MARKS: dict[AskNeed, str] = {
    "met": "Needs the ask met.",
    "unmet-at-end": "The price of the ask still unmet at the end.",
}


def _consequences(encounter: Encounter) -> str:
    """The consequence list, one entry a line: its id, severity, name, when it is earned and what
    it falls on, where the ask must stand for it, with the wound card a wound lays and the item
    an `item-gained` gives."""
    cards = {card.id: card for card in encounter.wound_cards}
    spoils = {item.id: item for item in encounter.spoils}

    def line(entry: ConsequenceEntry) -> str:
        text = (
            f"- {entry.id} ({entry.severity}): {entry.name} When: {entry.when} "
            f"Falls on: {_falls_on(entry)}."
        )
        if entry.ask is not None:
            text += f" {_ASK_MARKS[entry.ask]}"
        if entry.card is not None:
            card = cards[entry.card]
            text += f" Lays the wound card {card.name}. Cost: {card.cost}"
        if entry.item is not None:
            text += f" Gives the item {spoils[entry.item].name}."
        return text

    return _tagged("consequences", (line(entry) for entry in encounter.consequences))


# --- the system prompt ----------------------------------------------------------------------------

# The law every being on the road keeps. Shared with the bake-off's grader.
WORLD = """\
Everyone on this road, seen or unseen, keeps the law of the guest:
- Shared salt is a truce.
- The unseen are bound by the exact words of a promise.
- Hosts expect leave to be asked aloud before anyone camps, pours or digs.
The road is caravan labour, trade and debt. Spirits are only ever "the unseen"."""

# How an encounter is judged: shared with the bake-off's grader, which judges the arbiter's picks
# by the same rules. What the crew can do and what is in the scene follow the owner's decisions
# "Only the loadout acts", what a turn ends with his "Consequences per step, no grade", where the
# ask stands his "A demand is met or not", and whether a touched cost fires his reading of
# 2026-11-24, which struck "A touched weakness always fires": likely to show, the arbiter's
# judgement whether it does (concept/decisions.md). The guardrails the server holds the outcome to
# are each stated once, here or in the arbiter's own rules below, as his "A narrative rogue, not
# a rules engine" asks.
# DRAFT for the owner's review: the agent's wording, revised after each paid bake-off; the
# revision after the 2026-11-24 15:33 luna-low run's grading made an ask with several parts met
# only in full, kept Watch from inviting or speaking unless a cost, the rite or a custom leads,
# kept a cost from shutting out a guest in the light, and made a spoken want need a piece that
# leads to it, with a case, since that run spoke one in every repeat of a case whose pieces lead
# nobody to. The owner has not settled them. Round 4 (after the 17:01 run) states his own word that
# a place's fixtures are there to use, where the line had said there was no rope or tool at all.
# Round 5 softens the firing rule and states the ask marks, the grave rule's own-claim reading and
# the Spent a rest ends, and keeps a grave entry on the turn its cost crosses, moving the other
# entry instead, since the server reads only the pick's own turn for the crossing. Round 6 (after
# the 23:28 run) states, among the id rules below, that a beat's action never calls its actor's
# own a thing the scene lacks, which the server now drops (ADR-0015). Round 7 (after the
# 2026-11-25 01:20 run, whose one grave swing came from a footprint cost claimed to step off the
# stakes) states that a cost crosses only by its own described act; no server check reads it.
JUDGING_RULES = f"""\
- The rolled truth is real. Reason from each part's why.
- The crew do not know the rolled truth; they know only what their beliefs say.
- The crew act only as their pieces and their beliefs lead them. They carry out what they believe \
with whatever committed piece can do it, a trait's gift included, reasoning from what that piece \
can do; the act need not echo the belief's words.
- What the threshold asks is met only when a committed piece does it: a forward member led there \
by a trait, a belief or what their stance plainly does, an item put to use, the rite, or a \
custom. A right move that nothing committed leads to does not happen. What the threshold asks is \
met from the turn a committed piece does it, and stays met; until then it is unmet. An ask with \
several parts is met only when every part holds; a piece that does only part of it does not meet \
it.
- A stance by itself never asks leave. Bargain asks for terms, not leave: a member in Bargain \
names a price for the night; they do not ask to enter. The crew ask leave aloud only when their \
rite or a custom makes them, whatever they believe.
- A member on Watch hangs back: they never invite, greet or speak for the crew. Only a cost of \
theirs that fires, the rite or a custom can make them speak.
- No member says aloud what they want unless a committed piece leads them to it, a trait, scar or \
wound whose cost speaks wants, the rite or a custom, however much the threshold wants a want \
spoken: under a silent hour and a vow of no names, with no such piece, nobody forward says what \
they want.
- A cost never shuts out a guest already in the light: a cost that bars, ties or shuts acts on \
the gates, doors and flaps the scene has, with the guest inside.
- A tool the ask names can be replaced by any committed piece that does its job here, judged by \
the ask's why.
- The crew have only what the forward members carry, and what the place itself holds. The cargo, \
the caravan's stores and the back row's gear are out of reach: the caravan has no other water, \
salt, food, rope or tool. A place's own fixtures, where the scene gives them, are there to use: \
a well's ropes and bucket, a door, a fire.
- Never add an event, a person or a thing to the scene to make a cost fire or an ask be met.
- A cost the scene, as the encounter gives it, plainly touches is likely to show. Whether it \
fires is your judgement, and the story says so: a cost that fires goes among that turn's fired \
costs and is shown on its pages. A cost acts only through what its member is and carries: a \
cost that puts iron on things acts only through iron its member carries, so with no blade \
carried there is no knife to lay on a door. A gift helps when the scene gives it reason to. A \
held wound and Spent are costs only.
- Every forward member acts in turn 1: list each in turn 1's acted, so a touched cost or Spent \
can show from the first page. When Spent shows in a turn its member acts in, list `{SPENT}` \
among that turn's fired costs. A `rest` pick on that member ends their Spent at once: list no \
`{SPENT}` for them after it.
- What a committed piece gives or uses up to meet the ask, judged by the ask's why (a gift, a \
toll, salt on credit), is spent, not lost: it goes in spent_on_ask and is never a bad \
consequence.
- A piece used in a way nobody anticipated works when it makes sense in this scene.
- A piece helps because of what it is and what it does here, never because its words echo the \
challenge's words.
- Judge what each piece would actually do, however grandly it is described.
- A belief marked "{FALSE_BELIEF_MARK}" is wrong: the world does not bend to it.
- Stances, items, the rite and the customs all count. A custom is a vow that binds every forward \
member in every scene, whether it helps or hurts.
- Only a fired cost that made its member break what the challenge forbids can bring a grave \
consequence, and it falls on that member: a grave pick stands only on a turn whose fired costs \
hold one of its target's with crosses_forbids true.
- A cost breaks what the challenge forbids only when the act the cost itself describes is the \
forbidden act, or leads straight into it in this scene, never through a chain of what else its \
member might then do: a cost that counts aloud breaks a line against counting, not one against \
leaving a path. The fired cost's reason and the story show that act breaking the line.
- Each turn ends with at most one consequence from the encounter's list, or none, and each entry \
is picked at most once. A grave entry is never moved: it goes on the turn its cost crosses the \
line, and any other entry whose fact holds on that turn moves instead. When any other entry's \
`when` holds, pick it, on the turn its fact first holds or, if that turn has its pick, the next \
one left without a pick: the ask's entry on the turn the ask is met. An entry about how the \
encounter ends goes on turn 3, or, if turn 3 has its pick, on the latest turn left without one.
- A pick agrees with the ask you record. An entry marked "Needs the ask met." stands only on a \
turn whose ask is met, or on an unmet turn when every later turn ends with a pick and turn 3's \
ask is met. An entry marked "The price of the ask still unmet at the end." stands only on a turn \
whose ask is unmet, with turn 3's ask unmet too."""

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
- Back-row members stayed behind. They never act, take a consequence, appear in a picture or \
speak in the debrief.
- Over the encounter, each member takes at most 1 new wound when two or more step forward, and \
the crew at most 2 new wounds; a grave consequence's wound counts toward neither.
- No consequence falls on a member once a grave `lost` or their second wound, a wound held going \
in counting, has taken them out of the encounter.
- The server drops any consequence, id, actor, item or picture the list or these rules do not \
allow, and the rest of the episode stands without it.
- Never narrate a death. Never decide or say who is lost, except by telling a grave consequence \
you picked in its entry's own words; the game decides whether it stands.
- Use only the ids this encounter gives, exactly as written.
- If the encounter seems odd or contradictory, judge it as written. Always return an episode.
</rules>

<ids_and_pictures>
- A beat's actor is a forward member's id, the challenge's id, or `crew` for the caravan as a \
whole; on a page, the rite and the customs act through `crew`.
- The committed pieces are the forward members, the items they carry, the rite and the customs. \
In judgement.pieces, acted and lights, name the rite and each custom by its own id, and credit a \
trait, scar, wound or Spent through its member's id; the challenge's id and `crew` are only a \
beat's actor or target.
- lights marks the pieces that come into play on that page. Light every piece you judge decisive \
on the page where it acts.
- A beat's item is one its actor carries, or, in a turn a cost of the actor's other than Spent \
fires, one another forward member carries, which that cost may take from their hands; `crew` may \
use any item a forward member carries, and the challenge carries none. A beat's target is an \
actor or a committed piece; an item the challenge takes from a member is its target. A beat's \
action calls a thing its actor's own ("his knife", "her rope") only when an item a forward member \
carries, or one an entry gives, is that thing; a page whose action names any other is dropped.
- close_up shows a carried item enlarged, on the page where the item that decides the encounter \
does its work.
- A fired liability names a forward member and one of their own sources: a trait or scar id, a \
wound card id they hold, or `spent` for a member who arrived Spent. crosses_forbids is true only \
when the cost made them break what the challenge forbids.
- Pictures come only from the picture menu, in the turns it allows. Give each page one or two: \
the acting member's portrait, the item in play, the challenge's main plate, a mood plate for the \
hour or the weather. Reveal vignettes belong to turn 3 and the aftermath.
</ids_and_pictures>

<story>
- The judgement's three turns and the story's three turns are the same turns: the story shows \
what the judgement decided. Each turn's story tells its picked consequence, if any, and no other \
entry's outcome.
- Each turn has 1 to 5 beats. Each beat is one page: one actor, one short action, one line.
- Write plain, concrete lines in the voice of a story told at a caravan's fire.
- The story, its titles included, never names a consequence's kind or id; it tells what happens.
- The debrief gives each forward member one line in their own voice; they may boast, grumble or \
misremember.
- The deciding lines name what decided the encounter, for the reveal page after the story.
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
