"""Runs arms x cases x repeats within the providers' limits and the budget cap, recording each call.

Every call goes through the same `arbiter.resolve_encounter` the game uses. A paid run builds each
arm's real model, and refuses before any call when an arm's model has no verified price or its
provider's key is missing. A dry run swaps only the chat model, for a `FakeArbiterChatModel` built
per call from the encounter, the case's expectation and a seed from (arm, case, repeat), and needs
no key.

Calls run concurrently, held per provider to `concurrency` at a time and, in a paid run, to `rpm`
per minute. Each attempt reserves its worst case with the `SpendGuard` first; once the guard
refuses, no new call is made, and the calls not made are returned, never recorded, so scoring's
denominators stay true. A transport error or timeout is retried with backoff; an `ArbiterFailure`
is a result and never retried. Each finished call is appended to `calls.jsonl` at once.
"""

import asyncio
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from loguru import logger

from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.prompt import PROMPT_VERSION
from narrative_rogue.arbiter.resolve import (
    ARBITER_MAX_OUTPUT_TOKENS,
    ArbiterFailure,
    Resolution,
    resolve_encounter,
)
from narrative_rogue.content.library import Content
from narrative_rogue.engine.llm import Provider, get_chat_model
from narrative_rogue.engine.rate_limiter import SlidingWindowLimiter
from narrative_rogue.evals.arms import Arm
from narrative_rogue.evals.capped_call import DEFAULT_LIMITS, CallLimits, call_within_cap
from narrative_rogue.evals.cases import (
    DEFAULT_REPEATS,
    DEFAULT_REWORD_REPEATS,
    EvalCase,
    build_encounter,
)
from narrative_rogue.evals.cost import (
    SpendGuard,
    arbiter_input_tokens,
    require_priced,
    worst_case_usd,
)
from narrative_rogue.evals.fake_model import FAKE_MODEL_NAME, FakeArbiterChatModel
from narrative_rogue.evals.measured import append_record
from narrative_rogue.evals.records import CallKey, CallRecord, record_of

__all__ = [
    "FakeModels",
    "PlannedCall",
    "RunResult",
    "check_keys",
    "fake_model_for",
    "plan_calls",
    "run_bakeoff",
]

@dataclass(frozen=True)
class PlannedCall:
    """One call a run plans: its place in the run's order (from 1), the arm, the case and the
    repeat (from 1)."""

    index: int
    arm: Arm
    case: EvalCase
    repeat: int


@dataclass(frozen=True)
class RunResult:
    """What a run did: how many calls it planned, the records of those it made (in the order
    they finished, as in calls.jsonl), the calls the budget cap stopped, and the place of the
    first call it stopped (the N of "stopped before call N of M"), or None."""

    planned: int
    records: tuple[CallRecord, ...]
    not_run: tuple[CallKey, ...]
    stopped_before: int | None


def plan_calls(
    arms: Sequence[Arm], cases: Sequence[EvalCase], *, repeats: int, reword_repeats: int
) -> list[PlannedCall]:
    """Every call of the run, repeat by repeat, then case by case, then arm by arm, so a run the
    cap stops early has covered every arm alike."""
    rounds = max(
        (case.runs(repeats=repeats, reword_repeats=reword_repeats) for case in cases), default=0
    )
    order = [
        (arm, case, repeat)
        for repeat in range(1, rounds + 1)
        for case in cases
        if repeat <= case.runs(repeats=repeats, reword_repeats=reword_repeats)
        for arm in arms
    ]
    return [
        PlannedCall(index=index, arm=arm, case=case, repeat=repeat)
        for index, (arm, case, repeat) in enumerate(order, start=1)
    ]


# Who builds a dry run's model for each call.
FakeModels = Callable[[PlannedCall, Encounter], FakeArbiterChatModel]


def fake_model_for(call: PlannedCall, encounter: Encounter) -> FakeArbiterChatModel:
    """The dry run's stand-in for one call: an episode whose turns end inside the case's
    expectation, the same one for the same arm, case and repeat."""
    return FakeArbiterChatModel(
        encounter=encounter,
        expect=call.case.expect,
        seed=f"{call.arm.name}/{call.case.id}/{call.repeat}",
    )


async def run_bakeoff(
    arms: Sequence[Arm],
    cases: Sequence[EvalCase],
    content: Content,
    *,
    calls_path: Path,
    guard: SpendGuard,
    dry_run: bool,
    repeats: int = DEFAULT_REPEATS,
    reword_repeats: int = DEFAULT_REWORD_REPEATS,
    limits: CallLimits = DEFAULT_LIMITS,
    measure_stream: bool = True,
    fake_models: FakeModels = fake_model_for,
) -> RunResult:
    """Run every arm on every case, `repeats` times for a scored case and `reword_repeats` for a
    rewording, appending each call's record to `calls_path` as it finishes.

    A paid run raises `UnpricedModelError` or `MissingApiKeyError` before any call.
    `guard` holds the run to its cap; pass the same guard on to the grader. `fake_models` builds
    a dry run's model per call (tests swap in failing ones); a paid run never uses it.
    """
    if not dry_run:
        require_priced(arm.model for arm in arms)
        check_keys(arms)
    plan = plan_calls(arms, cases, repeats=repeats, reword_repeats=reword_repeats)
    run = _Run(
        encounters={case.id: build_encounter(case, content) for case in cases},
        guard=guard,
        calls_path=calls_path,
        dry_run=dry_run,
        limits=limits,
        measure_stream=measure_stream,
        fake_models=fake_models,
        limiters={
            provider: limits.limiter(dry_run=dry_run)
            for provider in {arm.provider for arm in arms}
        },
    )
    calls_path.parent.mkdir(parents=True, exist_ok=True)
    logger.info(
        "Bake-off {}: {} call(s), {} arm(s) x {} case(s), cap ${:.2f}",
        "dry run" if dry_run else "paid run", len(plan), len(arms), len(cases), guard.cap_usd,
    )
    await asyncio.gather(*(run.call(planned) for planned in plan))
    stopped_before = run.started + 1 if run.not_run else None
    if stopped_before is not None:
        logger.warning(
            "Budget cap ${:.2f}: stopped before call {} of {}; spent ${:.4f}",
            guard.cap_usd, stopped_before, len(plan), guard.spent_usd,
        )
    return RunResult(
        planned=len(plan),
        records=tuple(run.records),
        not_run=tuple(run.not_run),
        stopped_before=stopped_before,
    )


def check_keys(arms: Sequence[Arm]) -> None:
    """Build each arm's model once, without calling it, so a missing key fails before any call
    (`MissingApiKeyError`)."""
    for tier, backup in dict.fromkeys((arm.tier, arm.backup) for arm in arms):
        get_chat_model(tier, backup=backup)


@dataclass
class _Run:
    """One run's shared state while its calls are in flight."""

    encounters: dict[str, Encounter]
    guard: SpendGuard
    calls_path: Path
    dry_run: bool
    limits: CallLimits
    measure_stream: bool
    fake_models: FakeModels
    limiters: dict[Provider, SlidingWindowLimiter]
    records: list[CallRecord] = field(default_factory=list)
    not_run: list[CallKey] = field(default_factory=list)
    # Calls whose first attempt the guard let through; none is let through once it refuses one.
    started: int = 0

    async def call(self, planned: PlannedCall) -> None:
        """Make one planned call, unless the cap has stopped the run, and record it."""
        key = CallKey(
            arm=planned.arm.name,
            role=planned.arm.role,
            model=planned.arm.model,
            called_model=FAKE_MODEL_NAME if self.dry_run else planned.arm.model,
            effort=planned.arm.effort,
            prompt_version=PROMPT_VERSION,
            case=planned.case.id,
            category=planned.case.category,
            repeat=planned.repeat,
        )
        record: CallRecord | None = None
        # Once stopped, a call is not made, and does not wait for the rate limit to say so.
        if not self.guard.stopped:
            async with self.limiters[planned.arm.provider]:
                record = await self._make(planned, key)
        if record is None:
            self.not_run.append(key)
            return
        append_record(self.calls_path, record)
        self.records.append(record)

    async def _make(self, planned: PlannedCall, key: CallKey) -> CallRecord | None:
        """The call's record, or None when the cap refused its first attempt."""
        encounter = self.encounters[planned.case.id]
        model = self.fake_models(planned, encounter) if self.dry_run else None

        async def resolve() -> Resolution | ArbiterFailure:
            try:
                return await resolve_encounter(
                    encounter,
                    chat_model=model,
                    tier=planned.arm.tier,
                    backup=planned.arm.backup,
                    effort=planned.arm.effort,
                    measure_stream=self.measure_stream,
                )
            except ArbiterFailure as failure:
                # The model's own failure is a result, never retried.
                return failure

        capped = await call_within_cap(
            self.guard,
            worst_case_usd(
                key.called_model, arbiter_input_tokens(encounter), ARBITER_MAX_OUTPUT_TOKENS
            ),
            resolve,
            _reported_cost,
            limits=self.limits,
            name=f"{key.arm} {key.case} #{key.repeat}",
        )
        if capped.outcome is None:
            return None
        self.started += 1
        return record_of(key, capped.outcome, capped.attempts)


def _reported_cost(outcome: Resolution | ArbiterFailure) -> float | None:
    """What an arbiter call reported it cost; None when it reported no usage."""
    return outcome.usage.cost_usd if outcome.usage else None
