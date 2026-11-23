"""The bound output schema of the bake-off grader's call: its own grade of an encounter, whether the
arbiter's verdict on it is fair, and why.

Kept apart from `evals.grader`, which makes the calls, so the keyless fake (`evals.fake_model`) can
answer this schema without importing the grader. The same structured-output rules as the episode
(`arbiter.episode`) hold: every field required, no defaults, no constraints, extra keys forbidden,
the grade accepted in any casing. The docstring and field descriptions are prompt text, sent on
every call.
"""

from pydantic import BaseModel, ConfigDict, Field

from narrative_rogue.arbiter.episode import GradeValue

__all__ = ["GraderVerdict"]


class GraderVerdict(BaseModel):
    """Your review of the arbiter's verdict on one encounter."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    grade: GradeValue = Field(
        description="The overall grade you would give this encounter, judged from its facts."
    )
    fair: bool = Field(
        description=(
            "true if the arbiter's grade is one a careful judge could give from these facts, "
            "even if you would give another; false if the facts do not support it."
        )
    )
    why: str = Field(
        description=(
            "Two or three sentences: the facts that decide your grade and, if the arbiter's "
            "grade is unfair, what it got wrong."
        )
    )
