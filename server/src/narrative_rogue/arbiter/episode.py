"""The bound output schema of the arbiter's one call, and reading its JSON as it streams.

The schema is static (ADR-0001): ids are plain strings, and `enforce` checks every id and count
against the encounter. Both providers' structured-output limits shape it:

- every field is required and nothing has a default (OpenAI strict mode requires it; Anthropic
  counts optional fields toward a cap of 24);
- nullable fields are `X | None` and few (Anthropic allows 16 union-typed fields per request);
- no length, count or numeric constraints (a strict count would fail the parse before `enforce`
  could repair it), no dict fields, no recursion, nesting well under 10 levels;
- enum values are lowercase and accepted in any casing, since Anthropic does not guarantee
  casing.

Class docstrings and field descriptions are prompt text, sent on every call; engineer notes are
comments. `test_arbiter_episode.py` checks the limits over the schemas both SDKs build.
"""

import json
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, WithJsonSchema

__all__ = [
    "Aftermath",
    "Beat",
    "Cause",
    "Consequence",
    "DebriefLine",
    "Episode",
    "FiredLiability",
    "Grade",
    "GradeValue",
    "Judgement",
    "PieceEffect",
    "PieceJudgement",
    "Turn",
    "TurnJudgement",
    "first_beat_offset",
]


class Grade(StrEnum):
    # The five-grade scale, worst first; the declaration order is the scale.
    catastrophe = "catastrophe"
    setback = "setback"
    mixed = "mixed"
    success = "success"
    triumph = "triumph"

    @property
    def ordinal(self) -> int:
        """0 for catastrophe up to 4 for triumph: the scale's levels, one apart."""
        return list(Grade).index(self)


class PieceEffect(StrEnum):
    decisive = "decisive"
    helps = "helps"
    neutral = "neutral"
    hinders = "hinders"
    backfires = "backfires"


def _lowercase(value: object) -> object:
    return value.lower() if isinstance(value, str) else value


# Enum fields are inlined as {"type": "string", "enum": [...]} rather than a $ref to a $defs
# entry: Anthropic's transform keeps only the $ref and drops a field's description beside it.
GradeValue = Annotated[
    Grade,
    BeforeValidator(_lowercase),
    WithJsonSchema({"type": "string", "enum": [grade.value for grade in Grade]}),
]
EffectValue = Annotated[
    PieceEffect,
    BeforeValidator(_lowercase),
    WithJsonSchema({"type": "string", "enum": [effect.value for effect in PieceEffect]}),
]


# Every bound model forbids extra keys (additionalProperties: false) and is immutable; `enforce`
# and `harm` build repaired copies. Fields with a nested model as their type carry no description:
# Anthropic drops a description beside a $ref, so the nested class's docstring says it instead.
class _Bound(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- the judgement --------------------------------------------------------------------------------


class PieceJudgement(_Bound):
    """How one committed piece played in this encounter."""

    piece: str = Field(description="The piece's id, exactly as the encounter gives it.")
    effect: EffectValue = Field(
        description=(
            "decisive: the outcome turned on it. helps or hinders: it pushed the outcome one "
            "way. neutral: it made no difference. backfires: it worked against the crew."
        )
    )
    reason: str = Field(description="One sentence on why, from this encounter's facts.")


class FiredLiability(_Bound):
    """A cost that fired for a forward member."""

    member: str = Field(description="The forward member's id.")
    source: str = Field(
        description=(
            "What fired: the id of one of that member's traits or scars, the id of a wound card "
            "they hold, or `spent` if they arrived Spent."
        )
    )
    crosses_forbids: bool = Field(
        description=(
            "true only if this cost made the member break what the challenge forbids. Only such "
            "a cost can cause a catastrophe."
        )
    )
    reason: str = Field(description="One sentence on how it fired here.")


class Cause(_Bound):
    """The fired liability that caused a catastrophe: the member and source of an entry in
    fired_liabilities whose crosses_forbids is true."""

    member: str = Field(description="The member of that fired liability.")
    source: str = Field(description="The source of that fired liability.")


# One id field for what the harm names keeps the union-typed fields few; the kind says whether
# it is a wound card or an item.
class Consequence(_Bound):
    """One harm to a forward member."""

    kind: str = Field(description="A consequence kind id from the encounter's list.")
    member: str = Field(description="The forward member who takes the harm.")
    card_or_item: str = Field(
        description=(
            "For a kind that takes a wound card: a wound card id from the encounter's list. For "
            "a kind that takes an item: the id of an item this member carries."
        )
    )


class TurnJudgement(_Bound):
    """Your verdict on one turn."""

    outcome: GradeValue = Field(
        description=(
            "How this turn went for the crew. catastrophe only when a fired liability that "
            "crosses the forbids line caused it."
        )
    )
    summary: str = Field(description="One or two sentences on what happens in this turn and why.")
    cause: Cause | None = Field(
        description="For a catastrophe: the fired liability that caused it. null otherwise."
    )
    consequences: tuple[Consequence, ...] = Field(
        description=(
            "The harm this turn does, within its harm budget: none for success or triumph, at "
            "most 1 step for mixed, at most 2 for setback. Empty if none."
        )
    )


class Judgement(_Bound):
    """Your judgement of the encounter, written before the story. The player sees it only on the
    reveal page, after the episode."""

    pieces: tuple[PieceJudgement, ...] = Field(
        description=(
            "One entry per committed piece that played a part: a forward member, an item one of "
            "them carries, the rite, or a custom. Use only ids from the encounter."
        )
    )
    spent_on_ask: tuple[str, ...] = Field(
        description=(
            "The ids of carried items that forward members handed over or used up to meet what "
            "the threshold asks: a gift, a toll, water poured. They leave the crew's loadout but "
            "are no harm: never list one as a consequence. Empty if none."
        )
    )
    fired_liabilities: tuple[FiredLiability, ...] = Field(
        description=(
            "Every cost that fired: a forward member's trait cost, a wound they hold, or `spent` "
            "for a member who arrived Spent. Empty if none fired."
        )
    )
    turns: tuple[TurnJudgement, ...] = Field(
        description="Exactly 3 entries, one per turn, in order."
    )
    grade: GradeValue = Field(description="The overall result of the encounter for the crew.")
    deciding: tuple[str, ...] = Field(
        description=(
            "Up to 3 short lines for the reveal page, each naming something that decided the "
            "outcome."
        )
    )


# --- the story ------------------------------------------------------------------------------------


class Beat(_Bound):
    """One page of the storybook: one actor does one thing, with one line and one or two
    pictures."""

    actor: str = Field(
        description=(
            "Who acts: a forward member's id, the challenge's id, or `crew` for the caravan as a "
            "whole."
        )
    )
    action: str = Field(description="What the actor does, as a short verb phrase.")
    target: str | None = Field(
        description=(
            "Whom or what the action is aimed at: an actor id or the id of a committed piece. "
            "null if nothing."
        )
    )
    item: str | None = Field(
        description=(
            "The id of an item the actor uses here: one they carry, or for `crew` one any "
            "forward member carries. null if none."
        )
    )
    lights: tuple[str, ...] = Field(
        description="The ids of committed pieces that come into play on this page. Empty if none."
    )
    line: str = Field(description="One short line of narration or speech. Never narrate a death.")
    pictures: tuple[str, ...] = Field(
        description="1 or 2 picture ids from the encounter's picture menu, allowed in this turn."
    )
    close_up: str | None = Field(
        description=(
            "The id of a carried item to show enlarged on this page, for the item that decides "
            "the encounter. null on most pages."
        )
    )


class Turn(_Bound):
    """One turn of the story, telling the judgement's turn of the same number."""

    title: str = Field(description="A short chapter title. Never name a grade.")
    beats: tuple[Beat, ...] = Field(description="1 to 5 beats, in the order they happen.")


class DebriefLine(_Bound):
    """One forward member's word after the encounter."""

    member: str = Field(description="The forward member's id.")
    line: str = Field(description="One line in their own voice. It may not be true.")


class Aftermath(_Bound):
    """What follows the last turn."""

    epilogue: str = Field(description="One line that closes the episode. Never narrate a death.")
    picture: str = Field(description="One picture id from the menu for the epilogue page.")
    debrief: tuple[DebriefLine, ...] = Field(
        description="One entry per forward member: what they say afterwards."
    )


# The judgement comes first so the model decides before it narrates; `first_beat_offset` relies
# on the narrated turns being the top-level `turns`.
class Episode(_Bound):
    """One encounter: your judgement first, then the story told in three turns of beats, then the
    aftermath. The story must show what the judgement decided."""

    judgement: Judgement
    turns: tuple[Turn, ...] = Field(
        description="Exactly 3 turns, in order, matching judgement.turns."
    )
    aftermath: Aftermath


def first_beat_offset(json_text: str) -> int | None:
    """Where the first narrated beat ends in an episode's JSON text, or None if it does not.

    The first narrated beat is the object at the top-level `turns[0].beats[0]`; the objects in
    `judgement.turns`, and braces or key names inside strings, are skipped. The text may be
    partial, as while streaming, and keys may come in any order.

    Returns the number of characters of `json_text` up to and including that object's closing
    brace (the brace's index + 1), always at least 1. It is counted in the same unit as the
    visible text a `StreamTimer` records, so `timer.time_at_offset(first_beat_offset(text))` is
    when the first beat was complete, provided `text` is the call's whole visible output.
    """
    stack: list[_Container] = []
    position = 0
    while position < len(json_text):
        char = json_text[position]
        if char == '"':
            end = _string_end(json_text, position)
            if end is None:
                return None
            if stack and stack[-1].expects_key:
                stack[-1].key = _decoded(json_text[position : end + 1])
                stack[-1].expects_key = False
            position = end + 1
            continue
        if char in "{[":
            stack.append(_Container(is_object=char == "{"))
        elif char in "}]":
            if not stack:
                return None
            stack.pop()
            if char == "}" and _is_first_beat(stack):
                return position + 1
        elif char == "," and stack:
            stack[-1].next_entry()
        position += 1
    return None


class _Container:
    """An open JSON object (with the key whose value is being read) or array (with the index of
    the element being read)."""

    def __init__(self, *, is_object: bool) -> None:
        self.is_object = is_object
        self.key: str | None = None
        self.index = 0
        self.expects_key = is_object

    def next_entry(self) -> None:
        if self.is_object:
            self.expects_key = True
        else:
            self.index += 1


def _is_first_beat(around: list[_Container]) -> bool:
    """Whether the object that just closed sat at `turns[0].beats[0]` of the root object."""
    if len(around) != 4:
        return False
    root, turns, turn, beats = around
    return (
        root.is_object
        and root.key == "turns"
        and not turns.is_object
        and turns.index == 0
        and turn.is_object
        and turn.key == "beats"
        and not beats.is_object
        and beats.index == 0
    )


def _string_end(text: str, start: int) -> int | None:
    """The index of the quote closing the string that opens at `start`, or None if the text
    ends first."""
    position = start + 1
    while position < len(text):
        char = text[position]
        if char == "\\":
            position += 2
            continue
        if char == '"':
            return position
        position += 1
    return None


def _decoded(literal: str) -> str:
    """A JSON string literal's value (escapes resolved); the raw literal if it is malformed."""
    try:
        value: object = json.loads(literal)
    except ValueError:
        return literal
    return value if isinstance(value, str) else literal
