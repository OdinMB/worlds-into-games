"""One model call made within a run's budget cap and its limits: every attempt reserves its worst
case with the `SpendGuard` before it is made, a transport error or a timeout is retried with
backoff, or after as long as the provider's Retry-After asks where that is longer (`engine.retry`),
and each attempt's reservation settles to what it reported it cost.

Shared by the arbiter's calls (`evals.runner`) and the grader's (`evals.grader`), so the cap and
the limits (`CallLimits`) are held one way. The call returns its outcome, a model's own failure
included, and is never retried for it; only a transport error or a timeout raises, and only those
are retried. An attempt that raises reported no cost, so its worst case stays counted against the
cap.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from worlds_into_games.engine.rate_limiter import SlidingWindowLimiter
from worlds_into_games.engine.retry import retry_with_backoff
from worlds_into_games.evals.cost import BudgetExceeded, SpendGuard

__all__ = ["DEFAULT_LIMITS", "CallLimits", "CappedOutcome", "call_within_cap"]


@dataclass(frozen=True)
class CallLimits:
    """How hard a run may press each provider, and how long it waits on one attempt. `rpm`
    applies to paid runs only: a dry run reaches no provider."""

    concurrency: int = 4
    rpm: int = 50
    call_timeout_s: float = 300.0
    max_attempts: int = 3
    retry_base_delay_s: float = 2.0

    def limiter(self, *, dry_run: bool) -> SlidingWindowLimiter:
        """A limiter holding one provider's calls to these limits."""
        return SlidingWindowLimiter(
            rpm=None if dry_run else self.rpm, max_concurrent=self.concurrency
        )


DEFAULT_LIMITS = CallLimits()


@dataclass(frozen=True)
class CappedOutcome[T]:
    """How a capped call ended. `outcome` is what the call returned, or the exception that ended
    it (a transport error or timeout that outlasted its retries, or `BudgetExceeded` when the cap
    refused a retry), or None when the cap refused its first attempt. `attempts` counts the
    attempts the cap let through."""

    outcome: T | Exception | None
    attempts: int


async def call_within_cap[T](
    guard: SpendGuard,
    worst_case_usd: float,
    call: Callable[[], Awaitable[T]],
    cost_of: Callable[[T], float | None],
    *,
    limits: CallLimits,
    name: str,
) -> CappedOutcome[T]:
    """Make `call` within `guard`'s cap, each attempt holding `worst_case_usd` until it settles
    to `cost_of` its result (None: unreported, so the worst case stays held), with `limits`'
    attempts, retry delay and timeout."""
    attempts = 0

    async def attempt() -> T | BudgetExceeded:
        nonlocal attempts
        try:
            held = guard.reserve(worst_case_usd)
        except BudgetExceeded as refused:
            return refused
        attempts += 1
        try:
            result = await call()
        except BaseException:
            # A transport error or a timeout: whatever the provider billed went unreported.
            guard.settle(held, None)
            raise
        guard.settle(held, cost_of(result))
        return result

    outcome: T | Exception
    try:
        outcome = await retry_with_backoff(
            attempt,
            max_attempts=limits.max_attempts,
            base_delay=limits.retry_base_delay_s,
            timeout=limits.call_timeout_s,
            operation_name=name,
        )
    except Exception as error:
        outcome = error
    if isinstance(outcome, BudgetExceeded) and attempts == 0:
        return CappedOutcome(outcome=None, attempts=0)
    return CappedOutcome(outcome=outcome, attempts=attempts)
