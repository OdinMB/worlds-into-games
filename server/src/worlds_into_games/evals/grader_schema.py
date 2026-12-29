"""The bound output schema of the bake-off grader's call: the kind of consequence it would pick on
each of the encounter's turns, whether the arbiter's picks are fair, and why.

Kept apart from `evals.grader`, which makes the calls, so the keyless fake (`evals.fake_model`) can
answer this schema without importing the grader. The same structured-output rules as the episode
(`arbiter.episode`) hold: every field required, no defaults, no constraints, extra keys forbidden,
the kinds inlined as an enum and accepted in any casing. `kinds` has no count constraint, so a
verdict with the wrong number of kinds parses and is recorded as invalid (`has_every_turn`) rather
than failing the parse. The docstring and field descriptions are prompt text, sent on every call.
"""

from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, WithJsonSchema

from worlds_into_games.arbiter.encounter import ALL_TURNS
from worlds_into_games.evals.picks import KIND_ORDER, PickKind

__all__ = ["GraderVerdict"]


def _lowercase(value: object) -> object:
    return value.lower() if isinstance(value, str) else value


# Inlined rather than a $ref, as the episode's enums are: Anthropic drops a description beside one.
KindValue = Annotated[
    PickKind,
    BeforeValidator(_lowercase),
    WithJsonSchema({"type": "string", "enum": [kind.value for kind in KIND_ORDER]}),
]


class GraderVerdict(BaseModel):
    """Your review of the arbiter's picks on one encounter."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kinds: tuple[KindValue, ...] = Field(
        description=(
            "Exactly 3 entries, one per turn, in order: the kind of consequence you would end "
            "that turn with, judged from its facts. good, bad or grave for an entry of that "
            "severity on the encounter's list; none for no consequence."
        )
    )
    fair: bool = Field(
        description=(
            "true if a careful judge could make the arbiter's picks from these facts, even if "
            "you would pick otherwise; false if the facts do not support them."
        )
    )
    why: str = Field(
        description=(
            "Two or three sentences: the facts that decide your picks and, if the arbiter's are "
            "unfair, what it got wrong."
        )
    )

    @property
    def has_every_turn(self) -> bool:
        """Whether the verdict gives one kind for each of the encounter's turns, no more, no
        fewer."""
        return len(self.kinds) == len(ALL_TURNS)
