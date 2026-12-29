"""What every record of a bake-off model call shares, and what is done alike with any of them.

The arbiter's calls (`evals.records`, kept in calls.jsonl) and the grader's (`evals.grader_records`,
kept in grader.jsonl) are both records of one model call on one arm's case and repeat. A
`CaseCall` names that call: the arm, its role, the case, its category and the repeat (the arbiter's
own call on the case, or the episode of it the grader graded), the model the call names, the model
actually called (the fake in a dry run) and the effort. A `MeasuredCall` adds how the call went as
measured: the tries it took, the error that ended it, and the tokens and cost it reported. A cost of
None means it went unreported, never that it was free.

A run keeps each kind of record in a file of JSON lines, one record per line (`append_record`,
`read_records`), and `spend_of` gives what any of them reported they cost. `CallTokens` reads any
such line for what projecting a new run needs of it alone (its arm, its models and its tokens),
ignoring every other key, so a line in a format the strict records no longer take still projects.
"""

import math
from collections.abc import Iterable
from pathlib import Path
from typing import NamedTuple

from pydantic import BaseModel, ConfigDict, ValidationError

from worlds_into_games.engine.cost import LLMUsage
from worlds_into_games.evals.arms import ArmRole
from worlds_into_games.evals.cases import Category

__all__ = [
    "CallTokens",
    "CaseCall",
    "MeasuredCall",
    "RecordModel",
    "Spend",
    "TokenCounts",
    "append_record",
    "read_records",
    "spend_of",
    "token_counts",
]


class RecordModel(BaseModel):
    """Part of a record as a run's files keep it: no field it does not name, never changed."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class TokenCounts(RecordModel):
    """The call's usage: `input` includes the cache reads and writes, `output` the reasoning."""

    input: int
    cache_read: int
    cache_write: int
    output: int
    reasoning: int


def token_counts(usage: LLMUsage) -> TokenCounts:
    """A call's usage as a record keeps its tokens."""
    return TokenCounts(
        input=usage.input_tokens,
        cache_read=usage.cache_read_tokens,
        cache_write=usage.cache_write_tokens,
        output=usage.output_tokens,
        reasoning=usage.reasoning_tokens,
    )


class CaseCall(RecordModel):
    """Which model call: on which arm's case and repeat (from 1), naming which model, and calling
    which."""

    arm: str
    role: ArmRole
    case: str
    category: Category
    repeat: int
    model: str
    called_model: str
    effort: str


class MeasuredCall(CaseCall):
    """A model call that was made, as measured: `attempts` counts the tries it took, `error` says
    what ended it when it failed, and `tokens` and `cost_usd` are what it reported (None:
    unreported)."""

    attempts: int
    error: str | None = None
    tokens: TokenCounts | None = None
    cost_usd: float | None = None


class CallTokens(BaseModel):
    """Any record of a model call, read for its tokens alone: the arm, the model the call names
    and the model actually called, and the tokens it reported (None: unreported). Every other key
    is ignored."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    arm: str
    model: str
    called_model: str
    tokens: TokenCounts | None = None


def append_record(path: Path, record: MeasuredCall) -> None:
    """Add `record` to the end of `path` as one JSON line, written through when this returns."""
    with path.open("a", encoding="utf-8") as lines:
        lines.write(record.model_dump_json() + "\n")


def read_records[R: BaseModel](path: Path, kind: type[R]) -> list[R]:
    """Every record in the JSON-lines file `path`, in file order, each a `kind`; `ValueError`
    naming a line that is none."""
    records: list[R] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            records.append(kind.model_validate_json(line))
        except ValidationError as error:
            raise ValueError(f"{path}, line {number}: not a {kind.__name__}: {error}") from error
    return records


class Spend(NamedTuple):
    """What calls reported they cost, and how many reported no cost: unknown, never free."""

    spent_usd: float
    calls_without_cost: int


def spend_of(records: Iterable[MeasuredCall]) -> Spend:
    """What `records` reported they cost, and how many of them reported nothing."""
    costs = [record.cost_usd for record in records]
    return Spend(
        spent_usd=math.fsum(cost for cost in costs if cost is not None),
        calls_without_cost=sum(cost is None for cost in costs),
    )
