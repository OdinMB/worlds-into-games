"""The bound output schema of the arbiter's one call. Reading its JSON as it streams is
`arbiter.episode_stream`.

A turn is one of the encounter's three steps (the owner's word): what happened in it, the costs
that fired, where the ask stands, and the one consequence from the encounter's list it ends with,
or none. There is no grade.

The schema is static within a world (ADR-0001, ADR-0068): ids are plain strings, and `enforce`
checks every id and count against the encounter. Both providers' structured-output limits shape it:

- every field is required and nothing has a default (OpenAI strict mode requires it; Anthropic
  counts optional fields toward a cap of 24);
- nullable fields are `X | None` and few (Anthropic allows 16 union-typed fields per request);
- no length, count or numeric constraints (a strict count would fail the parse before `enforce`
  could repair it), no dict fields, no recursion, nesting well under 10 levels;
- enum values are lowercase and accepted in any casing, since Anthropic does not guarantee
  casing.

An `Episode` is also stored in each crossed threshold's record (`run.state.ThresholdRecord`) for as
long as runs are kept, and no field here may have a default. So whoever changes its shape also
writes how the old shape is read there, such as a validator that runs before the record's own:
otherwise every run already begun answers 500.

Class docstrings and field descriptions are prompt text, sent on every call; engineer notes are
comments. A `{name}` in one stands for a word of the world's own or for one of the server's limits
(`arbiter.limits`), which `episode_form` writes out; `Episode` itself, with its names still in it,
is never sent. `test_arbiter_episode.py` checks the providers' limits over the schemas both SDKs
build.
"""

from collections.abc import Mapping
from enum import StrEnum
from functools import cache
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, WithJsonSchema

from worlds_into_games.arbiter.limits import (
    MAX_BEATS_PER_TURN,
    MAX_DECIDING_LINES,
    MAX_PICTURES_PER_BEAT,
    TURNS,
    spelled,
    up_to,
)
from worlds_into_games.content.setting import SettingWords

__all__ = [
    "Aftermath",
    "Ask",
    "Beat",
    "DebriefLine",
    "Episode",
    "FiredLiability",
    "Judgement",
    "PieceEffect",
    "PieceJudgement",
    "Turn",
    "TurnJudgement",
    "episode_form",
]


class Ask(StrEnum):
    # Where what the threshold asks stands at the end of a turn: met or not, the owner's "A
    # demand is met or not" (concept/decisions.md). An ask done only in part is unmet; a list
    # entry may still reward specific partial help, which is content.
    met = "met"
    unmet = "unmet"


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
AskValue = Annotated[
    Ask,
    BeforeValidator(_lowercase),
    WithJsonSchema({"type": "string", "enum": [ask.value for ask in Ask]}),
]
EffectValue = Annotated[
    PieceEffect,
    BeforeValidator(_lowercase),
    WithJsonSchema({"type": "string", "enum": [effect.value for effect in PieceEffect]}),
]


# Every bound model forbids extra keys (additionalProperties: false) and is immutable; `enforce`
# and `consequences` build repaired copies. Fields with a nested model as their type carry no
# description: Anthropic drops a description beside a $ref, so the nested class's docstring says it
# instead.
class _Bound(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- the judgement --------------------------------------------------------------------------------


class PieceJudgement(_Bound):
    """How one committed piece played in this encounter."""

    piece: str = Field(description="The piece's id, exactly as the encounter gives it.")
    effect: EffectValue = Field(
        description=(
            "decisive: the encounter turned on it. helps or hinders: it pushed the outcome one "
            "way. neutral: it made no difference. backfires: it worked against the crew."
        )
    )
    reason: str = Field(description="One sentence on why, from this encounter's facts.")


class FiredLiability(_Bound):
    """A cost that fired for a forward member."""

    member: str = Field(description="The forward member's id.")
    source: str = Field(
        description=(
            "What fired: the id of one of that member's traits or scars, or the id of a wound "
            "card they hold."
        )
    )
    crosses_forbids: bool = Field(
        description=(
            "true only if this cost made the member break what the challenge forbids. Only such "
            "a cost can bring a grave consequence."
        )
    )
    reason: str = Field(description="One sentence on how it fired here.")


# The facts come before the pick, so the model decides the consequence from them.
class TurnJudgement(_Bound):
    """Your verdict on one turn: what happened, then the one consequence it ends with, or none."""

    summary: str = Field(description="One or two sentences on what happens in this turn and why.")
    acted: tuple[str, ...] = Field(
        description=(
            "The ids of the committed pieces that act in this turn: forward members, the items "
            "they carry, the {rite}, the {customs}. Never the challenge or `crew`. Empty if none."
        )
    )
    fired: tuple[FiredLiability, ...] = Field(
        description=(
            "Every cost that fires in this turn: a forward member's trait cost or a wound they "
            "hold. Empty if none fired."
        )
    )
    ask: AskValue = Field(
        description=(
            "Where what the threshold asks stands at the end of this turn. met: a committed "
            "piece has done it, in this turn or an earlier one; once met, it stays met. unmet: "
            "no committed piece has done it yet. A piece that does only part of it does not "
            "meet it."
        )
    )
    consequence: str | None = Field(
        description=(
            "The id of the one entry from the encounter's list this turn ends with: one whose "
            "`when` holds, on the turn it first holds or the next turn left without a pick; a "
            "grave entry only on the turn its cost crosses the line. null for none."
        )
    )
    target: str | None = Field(
        description=(
            "What the consequence falls on: a forward member's id for one that falls on a "
            "member, the id of a carried item for one that falls on an item. null for one that "
            "falls on the {company}, and when no consequence is picked."
        )
    )
    reason: str = Field(description="One line on why this consequence, or why none.")


class Judgement(_Bound):
    """Your judgement of the encounter, written before the story. The player sees it only on the
    reveal page, after the episode."""

    pieces: tuple[PieceJudgement, ...] = Field(
        description=(
            "One entry per committed piece that played a part: a forward member, an item one of "
            "them carries, the {rite}, or {a_custom}. Use only ids from the encounter."
        )
    )
    spent_on_ask: tuple[str, ...] = Field(
        description=(
            "The ids of carried items that forward members handed over or used up to meet what "
            "the threshold asks: a gift, a toll, water poured. They leave the crew's loadout but "
            "are spent, not lost: never a consequence's target. Empty if none."
        )
    )
    turns: tuple[TurnJudgement, ...] = Field(
        description="Exactly {n_turns} entries, one per turn, in order."
    )
    deciding: tuple[str, ...] = Field(
        description=(
            "Up to {n_deciding_lines} short lines for the reveal page, each naming something that "
            "decided the outcome."
        )
    )


# --- the story ------------------------------------------------------------------------------------


class Beat(_Bound):
    """One page of the storybook: one actor does one thing, with one line and {pictures}
    pictures."""

    actor: str = Field(
        description=(
            "Who acts: a forward member's id, the challenge's id, or `crew` for the {company} as a "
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
        description=(
            "{n_pictures} picture ids from the encounter's picture menu, allowed in this turn."
        )
    )
    close_up: str | None = Field(
        description=(
            "The id of a carried item to show enlarged on this page, for the item that decides "
            "the encounter. null on most pages."
        )
    )


class Turn(_Bound):
    """One turn of the story, telling the judgement's turn of the same number."""

    title: str = Field(
        description="A short chapter title. It never names a consequence's kind."
    )
    beats: tuple[Beat, ...] = Field(description="{n_beats} beats, in the order they happen.")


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


# The judgement comes first so the model decides before it narrates, and the server can bound the
# story before its first beat streams; `episode_stream.first_beat_offset` and its `EpisodeReader`
# rely on the narrated turns being the top-level `turns`.
class Episode(_Bound):
    """One encounter: your judgement first, then the story told in {turns} turns of beats, then the
    aftermath. The story must show what the judgement decided."""

    judgement: Judgement
    turns: tuple[Turn, ...] = Field(
        description="Exactly {n_turns} turns, in order, matching judgement.turns."
    )
    aftermath: Aftermath


# --- the form in a world's words ------------------------------------------------------------------

# The server's limits, as the descriptions above name them: `{n_…}` in digits, else in words.
_LIMITS = {
    "{n_turns}": str(TURNS),
    "{turns}": spelled(TURNS),
    "{n_beats}": up_to(MAX_BEATS_PER_TURN),
    "{n_pictures}": up_to(MAX_PICTURES_PER_BEAT),
    "{pictures}": up_to(MAX_PICTURES_PER_BEAT, spelled),
    "{n_deciding_lines}": str(MAX_DECIDING_LINES),
}


@cache
def episode_form(words: SettingWords) -> type[Episode]:
    """`Episode` as the judge of one world is sent it: the same fields, described in that world's
    `words` and with the server's limits. What it parses is an `Episode`."""
    told = {
        **_LIMITS,
        "{rite}": words.the_rite,
        "{customs}": words.customs,
        "{a_custom}": words.custom,
        "{company}": words.company,
    }

    class Worded(Episode):
        @classmethod
        def model_json_schema(cls, *args: Any, **kwargs: Any) -> dict[str, Any]:
            return _in_words(Episode.model_json_schema(*args, **kwargs), told)

    # The provider is sent the class's name with the schema.
    Worded.__name__ = Worded.__qualname__ = Episode.__name__
    return Worded


def _in_words(node: Any, told: Mapping[str, str]) -> Any:
    """`node` of a JSON schema with each name of `told` written out in every text."""
    if isinstance(node, dict):
        return {key: _in_words(value, told) for key, value in node.items()}
    if isinstance(node, list):
        return [_in_words(value, told) for value in node]
    if isinstance(node, str):
        for name, word in told.items():
            node = node.replace(name, word)
    return node
