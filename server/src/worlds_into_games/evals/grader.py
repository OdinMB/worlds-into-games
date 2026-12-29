"""The bake-off's optional second grader: a larger model's review of each arm's typical verdict,
within the run's budget cap.

For every arm and scored case, the grader looks at the one modal episode `evals.modal` chooses by
seed: an ok call that ends with the case's modal outcome and one of its typical good counts
(`evals.outcomes`). An (arm, case) without one (its outcomes tied, or no ok call) is left
unchosen, and the result says so. The grader (the large tier: GPT-6 Sol at the tier's own
effort, its output capped at `GRADER_MAX_OUTPUT_TOKENS`, the SDK's own retries off, streamed
unless the run says not to) is sent the case's encounter, rebuilt with the case's own overrides
and shuffle, the episode's judgement, its picks and the case's expectation
(`evals.grader_prompt`); it answers with a `GraderVerdict`, one kind per turn.
A verdict with any other number of kinds is recorded as `invalid`, its kinds as given.

Every grader call goes through the run's `SpendGuard`, the one the arbiter's calls used, so both
count against one cap: each attempt reserves its worst case and settles to what it reported it
cost (`evals.capped_call`). Once the guard refuses, no further grader call is made, and the
episodes not graded are returned. A paid grading refuses before any call when the grader's model
has no verified price or its provider's key is missing; a dry run asks the fake model, which
returns the episode's own kinds, called fair. Each grading is appended to grader.jsonl as it
finishes (`evals.grader_records`).
"""

import asyncio
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from loguru import logger

from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.arbiter.prompt import render_encounter
from worlds_into_games.content.library import Content
from worlds_into_games.content.setting import Setting
from worlds_into_games.engine.cost import LLMUsage, tracked_calls
from worlds_into_games.engine.llm import (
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
from worlds_into_games.engine.rate_limiter import SlidingWindowLimiter
from worlds_into_games.evals.arms import Arm
from worlds_into_games.evals.capped_call import DEFAULT_LIMITS, CallLimits, call_within_cap
from worlds_into_games.evals.cases import EvalCase, build_encounter
from worlds_into_games.evals.cost import (
    ARBITER_VISIBLE_TOKENS,
    GraderCalls,
    SpendGuard,
    call_input_tokens,
    require_priced,
    worst_case_usd,
)
from worlds_into_games.evals.fake_model import FAKE_MODEL_NAME, FakeArbiterChatModel
from worlds_into_games.evals.grader_prompt import grader_message, grader_system_prompt
from worlds_into_games.evals.grader_records import GraderRecord, GraderStatus
from worlds_into_games.evals.grader_schema import GraderVerdict
from worlds_into_games.evals.measured import append_record, token_counts
from worlds_into_games.evals.modal import ModalEpisode, Unchosen, modal_episodes
from worlds_into_games.evals.picks import KIND_ORDER
from worlds_into_games.evals.records import CallRecord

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


def grader_input_tokens(message: str, setting: Setting) -> int:
    """The input tokens of one grader call with `message` on an encounter in `setting`, estimated
    (`call_input_tokens`)."""
    return call_input_tokens(grader_system_prompt(setting), message, GraderVerdict)


def grader_calls(arms: Sequence[Arm], cases: Sequence[EvalCase], content: Content) -> GraderCalls:
    """What grading a run of `arms` over `cases` would ask, for the cost projection: at most one
    call per arm and scored case, each as long as the largest scored case's encounter plus a
    judgement as long as a whole visible episode (`ARBITER_VISIBLE_TOKENS`), an upper bound."""
    scored = [case for case in cases if case.scored]
    encounters = (build_encounter(case, content) for case in scored)
    largest = max(
        (grader_input_tokens(render_encounter(each), each.setting) for each in encounters),
        default=0,
    )
    return GraderCalls(
        model=GRADER_MODEL,
        provider=model_provider(GRADER_TIER),
        effort=GRADER_EFFORT,
        calls=len(arms) * len(scored),
        input_tokens_per_call=largest + ARBITER_VISIBLE_TOKENS if scored else 0,
    )


# Who builds a dry run's grader for each modal episode.
FakeGraders = Callable[[ModalEpisode, Encounter], BaseChatModel]


def fake_grader_for(episode: ModalEpisode, encounter: Encounter) -> FakeArbiterChatModel:
    """The dry run's grader for one modal episode: the fake, which returns the episode's own
    kinds, called fair."""
    return FakeArbiterChatModel(
        encounter=encounter,
        expect=episode.case.expect,
        seed=f"grader/{episode.arm}/{episode.case.id}",
        judged_kinds=episode.kinds,
    )


@dataclass(frozen=True)
class GradingResult:
    """What a grading did: how many episodes it planned to grade; the records of those it graded,
    in the order they were chosen; the (arm, case)s without a modal episode; the episodes the
    budget cap stopped; and the place of the first one stopped (the N of "stopped before grading
    N of M"), or None."""

    planned: int
    records: tuple[GraderRecord, ...]
    unchosen: tuple[Unchosen, ...]
    not_graded: tuple[ModalEpisode, ...]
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
    `fake_graders` builds a dry run's grader per modal episode (tests swap in others); a paid
    grading never uses it.
    """
    if not dry_run:
        require_priced([GRADER_MODEL])
        # Built once without a call, so a missing key fails before any call.
        get_chat_model(GRADER_TIER)
    chosen = modal_episodes(records, cases, seed=seed)
    episodes = chosen.episodes
    encounters = {episode.case.id: build_encounter(episode.case, content) for episode in episodes}
    messages = [
        grader_message(episode.case, encounters[episode.case.id], episode.record)
        for episode in episodes
    ]
    grading = _Grading(
        setting=content.setting,
        guard=guard,
        path=grader_path,
        called_model=FAKE_MODEL_NAME if dry_run else GRADER_MODEL,
        limits=limits,
        limiter=limits.limiter(dry_run=dry_run),
        models=(lambda e: fake_graders(e, encounters[e.case.id])) if dry_run else None,
        stream=stream,
    )
    grader_path.parent.mkdir(parents=True, exist_ok=True)
    grader_path.touch()
    logger.info(
        "Grader {}: {} episode(s) to grade, {} (arm, case) without a modal episode",
        "dry run" if dry_run else GRADER_MODEL, len(episodes), len(chosen.unchosen),
    )
    to_grade = zip(episodes, messages, strict=True)
    outcomes = await asyncio.gather(*(grading.grade(e, message) for e, message in to_grade))
    graded = tuple(record for record in outcomes if record is not None)
    not_graded = tuple(e for e, record in zip(episodes, outcomes, strict=True) if record is None)
    stopped_before = len(graded) + 1 if not_graded else None
    if stopped_before is not None:
        logger.warning(
            "Budget cap ${:.2f}: grader stopped before grading {} of {}; spent ${:.4f}",
            guard.cap_usd, stopped_before, len(episodes), guard.spent_usd,
        )
    return GradingResult(
        planned=len(episodes),
        records=graded,
        unchosen=chosen.unchosen,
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

    # The one every episode's encounter carries, since all are built on the same content.
    setting: Setting
    guard: SpendGuard
    path: Path
    called_model: str
    limits: CallLimits
    limiter: SlidingWindowLimiter
    # A dry run's grader per modal episode; None builds the real grader model per call.
    models: Callable[[ModalEpisode], BaseChatModel] | None
    # Whether a grader model built per call streams.
    stream: bool

    async def grade(self, episode: ModalEpisode, message: str) -> GraderRecord | None:
        """Grade one modal episode unless the cap has stopped the grading; its record, or
        None."""
        # Once stopped, a call is not made, and does not wait for the rate limit to say so.
        if self.guard.stopped:
            return None
        async with self.limiter:
            model = self.models(episode) if self.models else None
            name = f"grader {episode.arm} {episode.case.id}"
            capped = await call_within_cap(
                self.guard,
                worst_case_usd(
                    self.called_model,
                    grader_input_tokens(message, self.setting),
                    GRADER_MAX_OUTPUT_TOKENS,
                ),
                lambda: _ask(message, self.setting, model, name, stream=self.stream),
                _reported_cost,
                limits=self.limits,
                name=name,
            )
        if capped.outcome is None:
            return None
        record = _record(episode, self.called_model, capped.outcome, capped.attempts)
        append_record(self.path, record)
        logger.info(
            "Grader {} {}: arbiter {}, grader {} ({}), fair {}",
            episode.arm, episode.case.id, list(episode.kinds),
            list(record.grader_kinds) if record.grader_kinds is not None else None,
            record.status, record.fair,
        )
        return record


def _reported_cost(answer: _Answer) -> float | None:
    return answer.usage.cost_usd if answer.usage else None


async def _ask(
    message: str, setting: Setting, model: BaseChatModel | None, label: str, *, stream: bool
) -> _Answer:
    """One grader call on an encounter in `setting`, with its own `tracked_calls` around it (whose
    entries also reach any tracking already running); a refusal or an unreadable or cut-off reply
    is an answer without a verdict, and a verdict without one kind per turn an invalid one, kept
    as given. Transport errors propagate."""
    # Only a model built here takes these; an injected one comes configured. One attempt is one
    # request: the SDK's own retries are off, since `call_within_cap` is the only retry layer and
    # reserves a worst case for every attempt (ADR-0040).
    overrides: dict[str, Any] = (
        {"max_tokens": GRADER_MAX_OUTPUT_TOKENS, "max_retries": 0} if model is None else {}
    )
    verdict: GraderVerdict | None = None
    status: GraderStatus = "ok"
    error: str | None = None
    with tracked_calls() as calls:
        try:
            verdict = await generate_structured(
                grader_system_prompt(setting),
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
    if verdict is not None and not verdict.has_every_turn:
        status = "invalid"
        error = f"the verdict gives {len(verdict.kinds)} kind(s), not one per turn"
    return _Answer(verdict=verdict, status=status, error=error, usage=calls[-1] if calls else None)


def _record(
    episode: ModalEpisode, called_model: str, outcome: _Answer | Exception, attempts: int
) -> GraderRecord:
    """The record of one grading, from how its call ended."""
    expect = episode.case.expect
    common: dict[str, Any] = {
        "arm": episode.arm,
        "role": episode.role,
        "case": episode.case.id,
        "category": episode.case.category,
        "repeat": episode.record.repeat,
        "model": GRADER_MODEL,
        "called_model": called_model,
        "effort": GRADER_EFFORT,
        "attempts": attempts,
        "arbiter_kinds": episode.kinds,
        "expect": tuple(turn.tokens for turn in expect),
        "expected_kinds": tuple(
            tuple(kind for kind in KIND_ORDER if kind in turn.kinds) for turn in expect
        ),
    }
    if isinstance(outcome, Exception):
        # A transport error or timeout that outlasted its retries, or the cap refusing a retry.
        return GraderRecord(
            **common, status="error", grader_kinds=None, fair=None, why=None,
            error=f"{type(outcome).__name__}: {outcome}",
        )
    verdict, usage = outcome.verdict, outcome.usage
    return GraderRecord(
        **common,
        status=outcome.status,
        grader_kinds=verdict.kinds if verdict else None,
        fair=verdict.fair if verdict else None,
        why=verdict.why if verdict else None,
        error=outcome.error,
        tokens=token_counts(usage) if usage else None,
        cost_usd=usage.cost_usd if usage else None,
    )
