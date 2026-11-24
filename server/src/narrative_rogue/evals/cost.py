"""What a bake-off run will cost, and the hard cap on what it may spend.

The projection prices the calls a run plans before any is made: per arm, calls x tokens per call
at the model's price through `calculate_cost`, then the grader's line and the total. Input tokens
come from the prompts the run will actually send, estimated with the one token heuristic and with
no cache reads, so they are an upper bound. Output tokens come from an earlier run's measured
means when one is given, and otherwise from the assumption table below.

The cap is held by `SpendGuard`: each call reserves its worst case before it is made (its input
estimate at the dearest input rate, cached or not, plus its whole output cap at the output price),
a call that could take the run past the cap is refused together with every call after it, and a
finished call's reservation is replaced by what it actually cost. A model with no verified price
can never run paid (`require_priced`).
"""

import json
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from itertools import count
from statistics import fmean
from types import MappingProxyType
from typing import Literal

from pydantic import BaseModel

from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.episode import Episode
from narrative_rogue.arbiter.prompt import SYSTEM_PROMPT, render_encounter
from narrative_rogue.content.library import Content
from narrative_rogue.engine.cost import calculate_cost, is_priced
from narrative_rogue.engine.llm import Provider
from narrative_rogue.evals.arms import Arm
from narrative_rogue.evals.cases import EvalCase, build_encounter
from narrative_rogue.evals.measured import CallTokens, MeasuredCall

__all__ = [
    "ARBITER_VISIBLE_TOKENS",
    "GRADER_LINE",
    "GRADER_VISIBLE_TOKENS",
    "REASONING_TOKENS",
    "BudgetExceeded",
    "CostLine",
    "CostProjection",
    "GraderCalls",
    "Reservation",
    "SpendGuard",
    "UnpricedModelError",
    "arbiter_input_tokens",
    "call_input_tokens",
    "estimate_tokens",
    "mean_output",
    "measured_output_means",
    "project_run_cost",
    "require_priced",
    "worst_case_usd",
]


def estimate_tokens(text: str) -> int:
    """About how many tokens `text` is: a quarter of its characters, rounded up. The one token
    heuristic for anything that has no tokenizer's count."""
    return math.ceil(len(text) / 4)


@cache
def _schema_text(schema: type[BaseModel]) -> str:
    return json.dumps(schema.model_json_schema())


def call_input_tokens(system_prompt: str, message: str, schema: type[BaseModel]) -> int:
    """The input tokens of one structured call, estimated: its system prompt, its message and the
    schema bound to it, which travels with every call and a provider may count as input. No cache
    reads, so an upper bound."""
    return estimate_tokens(system_prompt + message + _schema_text(schema))


def arbiter_input_tokens(encounter: Encounter) -> int:
    """The input tokens of one arbiter call on `encounter`, estimated (`call_input_tokens`)."""
    return call_input_tokens(SYSTEM_PROMPT, render_encounter(encounter), Episode)


# --- the assumptions ------------------------------------------------------------------------------

# Output tokens per call before any measured run exists. Every figure here is an assumption, not a
# measurement; a run's measured means replace them (`measured_output_means`).
#
# The visible episode JSON. Assumption: the arbiter-models brief's 1200 visible tokens per
# episode, plus the JSON keys around them.
ARBITER_VISIBLE_TOKENS = 2000
# The grader's visible verdict. Assumption.
GRADER_VISIBLE_TOKENS = 300
# Reasoning (thinking) tokens per call by provider and effort, billed as output on both providers.
REASONING_TOKENS: Mapping[tuple[Provider, str], int] = MappingProxyType(
    {
        # Assumption, with no source.
        (Provider.openai, "low"): 200,
        # Assumptions: the arbiter-models brief's inferred figures.
        (Provider.openai, "medium"): 400,
        (Provider.openai, "high"): 900,
        (Provider.anthropic, "low"): 1000,
        (Provider.anthropic, "medium"): 1750,
        (Provider.anthropic, "high"): 3750,
    }
)


def _assumed_output(provider: Provider, effort: str, visible: int, name: str) -> int:
    reasoning = REASONING_TOKENS.get((provider, effort))
    if reasoning is None:
        raise ValueError(
            f"{name}: no output assumption for {provider} at effort {effort!r}; add one to "
            f"REASONING_TOKENS in evals/cost.py or project from a measured run"
        )
    return visible + reasoning


# --- the projection -------------------------------------------------------------------------------

# The projection line and measured-means key of the bake-off's grader.
GRADER_LINE = "grader"

OutputSource = Literal["measured", "assumed"]


@dataclass(frozen=True)
class CostLine:
    """One arm's (or the grader's) projected spend. Tokens per call are means over the calls;
    `priced` is false for a model with no verified price, whose cost shows as 0."""

    name: str
    model: str
    priced: bool
    calls: int
    input_tokens_per_call: float
    output_tokens_per_call: float
    output_source: OutputSource
    cost_per_call_usd: float
    total_usd: float


@dataclass(frozen=True)
class CostProjection:
    arms: tuple[CostLine, ...]
    grader: CostLine | None
    total_usd: float

    @property
    def lines(self) -> tuple[CostLine, ...]:
        """Every line: the arms, then the grader's when there is one."""
        return (*self.arms, *([self.grader] if self.grader else []))


@dataclass(frozen=True)
class GraderCalls:
    """What the grader will be asked, as its module plans it: its model, provider and effort, how
    many calls, and the estimated input tokens of each."""

    model: str
    provider: Provider
    effort: str
    calls: int
    input_tokens_per_call: int


def project_run_cost(
    arms: Sequence[Arm],
    cases: Sequence[EvalCase],
    content: Content,
    *,
    repeats: int,
    reword_repeats: int,
    measured: Mapping[str, float] | None = None,
    grader: GraderCalls | None = None,
) -> CostProjection:
    """What running `arms` over `cases` (and the grader, when given) will cost. `measured` maps
    an arm's name, or `GRADER_LINE`, to its mean output tokens per call in an earlier run."""
    measured = measured or {}
    calls = input_tokens = 0
    for case in cases:
        runs = case.runs(repeats=repeats, reword_repeats=reword_repeats)
        calls += runs
        input_tokens += runs * arbiter_input_tokens(build_encounter(case, content))
    lines = tuple(
        _line(
            arm.name,
            arm.model,
            calls,
            input_tokens,
            *_output_per_call(
                arm.name, measured, arm.provider, arm.effort, ARBITER_VISIBLE_TOKENS
            ),
        )
        for arm in arms
    )
    grader_line = (
        _line(
            GRADER_LINE,
            grader.model,
            grader.calls,
            grader.calls * grader.input_tokens_per_call,
            *_output_per_call(
                GRADER_LINE, measured, grader.provider, grader.effort, GRADER_VISIBLE_TOKENS
            ),
        )
        if grader
        else None
    )
    every = (*lines, *([grader_line] if grader_line else []))
    return CostProjection(
        arms=lines, grader=grader_line, total_usd=math.fsum(line.total_usd for line in every)
    )


def _output_per_call(
    name: str, measured: Mapping[str, float], provider: Provider, effort: str, visible: int
) -> tuple[float, OutputSource]:
    if name in measured:
        return measured[name], "measured"
    return float(_assumed_output(provider, effort, visible, name)), "assumed"


def _line(
    name: str,
    model: str,
    calls: int,
    input_tokens: int,
    output_per_call: float,
    source: OutputSource,
) -> CostLine:
    total = calculate_cost(model, input_tokens, round(output_per_call * calls))
    return CostLine(
        name=name,
        model=model,
        priced=is_priced(model),
        calls=calls,
        input_tokens_per_call=input_tokens / calls if calls else 0.0,
        output_tokens_per_call=output_per_call,
        output_source=source,
        cost_per_call_usd=total / calls if calls else 0.0,
        total_usd=total,
    )


def mean_output(records: Iterable[MeasuredCall | CallTokens]) -> float | None:
    """The mean output tokens per call over `records`' calls that reported tokens. Only calls
    made on the model they name count, so a dry run's fake replies never stand in for it; None
    without one."""
    outputs = [
        record.tokens.output
        for record in records
        if record.tokens is not None and record.called_model == record.model
    ]
    return fmean(outputs) if outputs else None


def measured_output_means(records: Iterable[MeasuredCall | CallTokens]) -> dict[str, float]:
    """Each arm's `mean_output`, for the arms that have one."""
    by_arm: dict[str, list[MeasuredCall | CallTokens]] = {}
    for record in records:
        by_arm.setdefault(record.arm, []).append(record)
    return {arm: mean for arm, calls in by_arm.items() if (mean := mean_output(calls)) is not None}


# --- unpriced models ------------------------------------------------------------------------------


class UnpricedModelError(ValueError):
    """Models a paid run would call that have no verified price, so their spend could not be
    held to the cap."""

    def __init__(self, models: Sequence[str]) -> None:
        self.models = tuple(models)
        super().__init__(
            f"no verified price for {', '.join(self.models)}: a paid run never calls an unpriced "
            f"model; add its official list price to COST_PER_MILLION in engine/cost.py first"
        )


def require_priced(models: Iterable[str]) -> None:
    """Refuse a paid run that would call any model without a verified price."""
    unpriced = [model for model in dict.fromkeys(models) if not is_priced(model)]
    if unpriced:
        raise UnpricedModelError(unpriced)


# --- the hard cap ---------------------------------------------------------------------------------


def worst_case_usd(model: str, input_tokens: int, max_output_tokens: int) -> float:
    """The most one call can cost: every input token at its dearest rate (a provider may write a
    prompt to its cache unasked, as OpenAI's automatic caching does, and bill that above uncached
    input) and its whole output cap at the output price. 0 for an unpriced model, which only a dry
    run's fake can be."""
    # A bill is linear in how its input splits between uncached, cache reads and cache writes,
    # so its most is with all the input in one of them: (cache_read, cache_write) tokens.
    splits = ((0, 0), (input_tokens, 0), (0, input_tokens))
    return max(
        calculate_cost(model, input_tokens, max_output_tokens, read, write)
        for read, write in splits
    )


class BudgetExceeded(Exception):
    """A call the cap refused: making it could take the run past its cap."""

    def __init__(self, cap_usd: float, committed_usd: float, worst_case: float) -> None:
        self.cap_usd = cap_usd
        super().__init__(
            f"budget cap ${cap_usd:.2f} reached: ${committed_usd:.4f} spent or held, and the "
            f"next call could cost up to ${worst_case:.4f}"
        )


@dataclass(frozen=True)
class Reservation:
    """One call's held worst case, until it is settled."""

    number: int
    worst_case_usd: float


class SpendGuard:
    """The hard cap on one run's spend, shared by every call the run makes, the grader's too.

    `reserve` holds a call's worst case before the call is made, and refuses with
    `BudgetExceeded` when what is spent, what is held for calls in flight and this worst case
    together would pass the cap; from the first refusal on it refuses every call. `settle`
    replaces a reservation by the call's actual cost, or keeps its worst case as `unknown_usd`
    when the cost went unreported (a transport error, a timeout, a reply without usage). Neither
    awaits, so on one event loop no two calls interleave inside them.
    """

    def __init__(self, cap_usd: float) -> None:
        if cap_usd < 0:
            raise ValueError(f"a budget cap is never negative, not ${cap_usd}")
        self._cap = cap_usd
        self._spent = 0.0
        self._unknown = 0.0
        self._refused = 0
        self._stopped = False
        self._held: dict[int, float] = {}
        self._numbers = count(1)

    @property
    def cap_usd(self) -> float:
        return self._cap

    @property
    def spent_usd(self) -> float:
        """What settled calls reported they cost."""
        return self._spent

    @property
    def unknown_usd(self) -> float:
        """The worst cases kept for settled calls whose cost went unreported."""
        return self._unknown

    @property
    def reserved_usd(self) -> float:
        """The worst cases held for calls in flight."""
        return math.fsum(self._held.values())

    @property
    def committed_usd(self) -> float:
        """Spent, kept and held: what the cap is measured against."""
        return self._spent + self._unknown + self.reserved_usd

    @property
    def refused(self) -> int:
        """How many reservations were refused."""
        return self._refused

    @property
    def stopped(self) -> bool:
        """Whether the cap has refused a call, after which it refuses every call."""
        return self._stopped

    def reserve(self, worst_case_usd: float) -> Reservation:
        """Hold `worst_case_usd` for a call about to be made, or raise `BudgetExceeded`."""
        committed = self.committed_usd
        if self._stopped or committed + worst_case_usd > self._cap:
            self._stopped = True
            self._refused += 1
            raise BudgetExceeded(self._cap, committed, worst_case_usd)
        reservation = Reservation(next(self._numbers), worst_case_usd)
        self._held[reservation.number] = worst_case_usd
        return reservation

    def settle(self, reservation: Reservation, actual_usd: float | None) -> None:
        """Replace a held worst case by the call's actual cost; None keeps the worst case."""
        if self._held.pop(reservation.number, None) is None:
            raise ValueError(f"reservation {reservation.number} is not held; settle it once")
        if actual_usd is None:
            self._unknown += reservation.worst_case_usd
        else:
            self._spent += actual_usd
