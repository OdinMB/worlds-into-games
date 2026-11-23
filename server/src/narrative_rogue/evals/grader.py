"""The bake-off's optional second grader: a larger model's review of each arm's typical verdict,
within the run's budget cap.

For every arm and scored case, one ok episode carrying the modal grade is picked by seed
(`evals.modal`); a tie or a case without an ok episode is skipped, and the result says so. The
grader (the large tier: GPT-6 Sol at the tier's own effort, its output capped at
`GRADER_MAX_OUTPUT_TOKENS`, streamed unless the run says not to) is sent the case's encounter,
rebuilt with the case's own overrides and shuffle, and the episode's judgement
(`evals.grader_prompt`); it answers with a `GraderVerdict`.

Every grader call goes through the run's `SpendGuard`, the one the arbiter's calls used, so both
count against one cap: each attempt reserves its worst case and settles to what it reported it
cost (`evals.capped_call`). Once the guard refuses, no further grader call is made, and the picks
not graded are returned. A paid grading refuses before any call when the grader's model has no
verified price or its provider's key is missing; a dry run asks the fake model, which returns the
judged grade, called fair. Each grading is appended to grader.jsonl as it finishes
(`evals.grader_records`).
"""

import asyncio
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from loguru import logger

from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.prompt import render_encounter
from narrative_rogue.content.library import Content
from narrative_rogue.engine.cost import LLMUsage, tracked_calls
from narrative_rogue.engine.llm import (
    LLMRefusal,
    ModelTier,
    StructuredOutputError,
    default_effort,
    failure_kind,
    generate_structured,
    get_chat_model,
    model_id,
    model_provider,
)
from narrative_rogue.engine.rate_limiter import SlidingWindowLimiter
from narrative_rogue.evals.arms import Arm
from narrative_rogue.evals.capped_call import DEFAULT_LIMITS, CallLimits, call_within_cap
from narrative_rogue.evals.cases import EvalCase, build_encounter
from narrative_rogue.evals.cost import (
    ARBITER_VISIBLE_TOKENS,
    GraderCalls,
    SpendGuard,
    call_input_tokens,
    require_priced,
    worst_case_usd,
)
from narrative_rogue.evals.fake_model import FAKE_MODEL_NAME, FakeArbiterChatModel
from narrative_rogue.evals.grader_prompt import GRADER_SYSTEM_PROMPT, grader_message
from narrative_rogue.evals.grader_records import GraderRecord, GraderStatus
from narrative_rogue.evals.grader_schema import GraderVerdict
from narrative_rogue.evals.measured import append_record, token_counts
from narrative_rogue.evals.modal import ModalPick, Unpicked, pick_modal_calls
from narrative_rogue.evals.records import CallRecord

__all__ = [
    "GRADER_EFFORT",
    "GRADER_MAX_OUTPUT_TOKENS",
    "GRADER_MODEL",
    "GRADER_TIER",
    "FakeGraders",
    "GraderVerdict",
    "GradingResult",
    "fake_grader_for",
    "grade_modal_verdicts",
    "grader_calls",
    "grader_input_tokens",
]

# The grader: the large tier (GPT-6 Sol) at the tier's own effort, which engine.llm sets; the
# projection prices that effort, and the model is built with it.
GRADER_TIER = ModelTier.large
GRADER_EFFORT = default_effort(GRADER_TIER)
GRADER_MODEL = model_id(GRADER_TIER)
# The cap on one verdict's output tokens, reasoning included.
GRADER_MAX_OUTPUT_TOKENS = 16000


def grader_input_tokens(message: str) -> int:
    """The input tokens of one grader call with `message`, estimated (`call_input_tokens`)."""
    return call_input_tokens(GRADER_SYSTEM_PROMPT, message, GraderVerdict)


def grader_calls(arms: Sequence[Arm], cases: Sequence[EvalCase], content: Content) -> GraderCalls:
    """What grading a run of `arms` over `cases` would ask, for the cost projection: at most one
    call per arm and scored case, each as long as the largest scored case's encounter plus a
    judgement as long as a whole visible episode (`ARBITER_VISIBLE_TOKENS`), an upper bound."""
    scored = [case for case in cases if case.scored]
    largest = max(
        (
            grader_input_tokens(render_encounter(build_encounter(case, content)))
            for case in scored
        ),
        default=0,
    )
    return GraderCalls(
        model=GRADER_MODEL,
        provider=model_provider(GRADER_TIER),
        effort=GRADER_EFFORT,
        calls=len(arms) * len(scored),
        input_tokens_per_call=largest + ARBITER_VISIBLE_TOKENS if scored else 0,
    )


# Who builds a dry run's grader for each pick.
FakeGraders = Callable[[ModalPick, Encounter], BaseChatModel]


def fake_grader_for(pick: ModalPick, encounter: Encounter) -> FakeArbiterChatModel:
    """The dry run's grader for one pick: the fake, which returns the judged grade, called fair."""
    return FakeArbiterChatModel(
        encounter=encounter,
        band=pick.case.band,
        seed=f"grader/{pick.arm}/{pick.case.id}",
        judged_grade=pick.grade,
    )


@dataclass(frozen=True)
class GradingResult:
    """What a grading did: how many episodes it planned to grade; the records of those it graded,
    in the order they were picked; the (arm, case)s without an episode to pick; the picks the
    budget cap stopped; and the place of the first one stopped (the N of "stopped before grading
    N of M"), or None."""

    planned: int
    records: tuple[GraderRecord, ...]
    unpicked: tuple[Unpicked, ...]
    not_graded: tuple[ModalPick, ...]
    stopped_before: int | None


async def grade_modal_verdicts(
    records: Sequence[CallRecord],
    cases: Sequence[EvalCase],
    content: Content,
    *,
    grader_path: Path,
    guard: SpendGuard,
    dry_run: bool,
    seed: int | str = 0,
    limits: CallLimits = DEFAULT_LIMITS,
    stream: bool = True,
    fake_graders: FakeGraders = fake_grader_for,
) -> GradingResult:
    """Grade one modal episode per arm and scored case of the run `records` hold, appending each
    grading to `grader_path` (created empty first) as it finishes.

    A paid grading raises `UnpricedModelError` or `MissingApiKeyError` before any
    call or file. Pass the run's own `guard`, so the grader's spend counts against the same cap.
    A paid grading's calls stream unless `stream` is False (the run's `--no-stream`).
    `fake_graders` builds a dry run's grader per pick (tests swap in others); a paid grading never
    uses it.
    """
    if not dry_run:
        require_priced([GRADER_MODEL])
        # Built once without a call, so a missing key fails before any call.
        get_chat_model(GRADER_TIER)
    picked = pick_modal_calls(records, cases, seed=seed)
    encounters = {
        pick.case.id: build_encounter(pick.case, content) for pick in picked.picks
    }
    messages = [
        grader_message(pick.case, encounters[pick.case.id], pick.record) for pick in picked.picks
    ]
    grading = _Grading(
        guard=guard,
        path=grader_path,
        called_model=FAKE_MODEL_NAME if dry_run else GRADER_MODEL,
        limits=limits,
        limiter=limits.limiter(dry_run=dry_run),
        models=(lambda pick: fake_graders(pick, encounters[pick.case.id])) if dry_run else None,
        stream=stream,
    )
    grader_path.parent.mkdir(parents=True, exist_ok=True)
    grader_path.touch()
    logger.info(
        "Grader {}: {} episode(s) to grade, {} (arm, case) skipped (a tie or no ok episode)",
        "dry run" if dry_run else GRADER_MODEL, len(picked.picks), len(picked.unpicked),
    )
    to_grade = zip(picked.picks, messages, strict=True)
    outcomes = await asyncio.gather(*(grading.grade(pick, message) for pick, message in to_grade))
    graded = tuple(record for record in outcomes if record is not None)
    not_graded = tuple(
        pick for pick, record in zip(picked.picks, outcomes, strict=True) if record is None
    )
    stopped_before = len(graded) + 1 if not_graded else None
    if stopped_before is not None:
        logger.warning(
            "Budget cap ${:.2f}: grader stopped before grading {} of {}; spent ${:.4f}",
            guard.cap_usd, stopped_before, len(picked.picks), guard.spent_usd,
        )
    return GradingResult(
        planned=len(picked.picks),
        records=graded,
        unpicked=picked.unpicked,
        not_graded=not_graded,
        stopped_before=stopped_before,
    )


@dataclass(frozen=True)
class _Answer:
    """One grader call's answer: the verdict, or how it failed, and the call's usage."""

    verdict: GraderVerdict | None
    status: GraderStatus
    error: str | None
    usage: LLMUsage | None


@dataclass(frozen=True)
class _Grading:
    """One grading's shared means while its calls are in flight."""

    guard: SpendGuard
    path: Path
    called_model: str
    limits: CallLimits
    limiter: SlidingWindowLimiter
    # A dry run's grader per pick; None builds the real grader model per call.
    models: Callable[[ModalPick], BaseChatModel] | None
    # Whether a grader model built per call streams.
    stream: bool

    async def grade(self, pick: ModalPick, message: str) -> GraderRecord | None:
        """Grade one pick unless the cap has stopped the grading; its record, or None."""
        # Once stopped, a call is not made, and does not wait for the rate limit to say so.
        if self.guard.stopped:
            return None
        async with self.limiter:
            model = self.models(pick) if self.models else None
            name = f"grader {pick.arm} {pick.case.id}"
            capped = await call_within_cap(
                self.guard,
                worst_case_usd(
                    self.called_model, grader_input_tokens(message), GRADER_MAX_OUTPUT_TOKENS
                ),
                lambda: _ask(message, model, name, stream=self.stream),
                _reported_cost,
                limits=self.limits,
                name=name,
            )
        if capped.outcome is None:
            return None
        record = _record(pick, self.called_model, capped.outcome, capped.attempts)
        append_record(self.path, record)
        logger.info(
            "Grader {} {}: arbiter {}, grader {} ({}), fair {}",
            pick.arm, pick.case.id, pick.grade, record.grader_grade, record.status, record.fair,
        )
        return record


def _reported_cost(answer: _Answer) -> float | None:
    return answer.usage.cost_usd if answer.usage else None


async def _ask(message: str, model: BaseChatModel | None, label: str, *, stream: bool) -> _Answer:
    """One grader call with its own `tracked_calls` around it (whose entries also reach any
    tracking already running); a refusal or an unreadable or cut-off reply is an answer without
    a verdict. Transport errors propagate."""
    # Only a model built here takes the cap; an injected one comes configured.
    overrides: dict[str, Any] = {"max_tokens": GRADER_MAX_OUTPUT_TOKENS} if model is None else {}
    verdict: GraderVerdict | None = None
    status: GraderStatus = "ok"
    error: str | None = None
    with tracked_calls() as calls:
        try:
            verdict = await generate_structured(
                GRADER_SYSTEM_PROMPT,
                message,
                GraderVerdict,
                chat_model=model,
                tier=GRADER_TIER,
                label=label,
                max_attempts=1,
                stream=stream,
                **overrides,
            )
        except (LLMRefusal, StructuredOutputError) as failed:
            status, error = failure_kind(failed), str(failed)
    return _Answer(verdict=verdict, status=status, error=error, usage=calls[-1] if calls else None)


def _record(
    pick: ModalPick, called_model: str, outcome: _Answer | Exception, attempts: int
) -> GraderRecord:
    """The record of one grading, from how its call ended."""
    common: dict[str, Any] = {
        "arm": pick.arm,
        "role": pick.role,
        "case": pick.case.id,
        "category": pick.case.category,
        "repeat": pick.record.repeat,
        "model": GRADER_MODEL,
        "called_model": called_model,
        "effort": GRADER_EFFORT,
        "attempts": attempts,
        "arbiter_grade": pick.grade,
        "band": pick.case.band,
    }
    if isinstance(outcome, Exception):
        # A transport error or timeout that outlasted its retries, or the cap refusing a retry.
        return GraderRecord(
            **common, status="error", grader_grade=None, fair=None, why=None,
            error=f"{type(outcome).__name__}: {outcome}",
        )
    verdict, usage = outcome.verdict, outcome.usage
    return GraderRecord(
        **common,
        status=outcome.status,
        grader_grade=verdict.grade if verdict else None,
        fair=verdict.fair if verdict else None,
        why=verdict.why if verdict else None,
        error=outcome.error,
        tokens=token_counts(usage) if usage else None,
        cost_usd=usage.cost_usd if usage else None,
    )
