"""Telling one encounter as the owner's "When the judge fails" says (ADR-0020).

Up to `MAX_ATTEMPTS` calls on the same model, each bounded by `ATTEMPT_TIMEOUT_S`:

- a timeout or transport error (`engine.retry.is_retryable_error`) is retried after the next
  pause in `RETRY_PAUSES_S`, the doubling `retry_with_backoff` uses; that loop is not reused, since
  a telling also retries a kept episode and publishes between attempts;
- an `ArbiterFailure` (a refusal, an unreadable, truncated or rejected reply) is retried at once;
- any other error (an auth error, a missing key, a bug) never succeeds on retry, so it ends the
  telling at once, logged with its traceback;
- an episode is kept with its invented details dropped, unless it held two or more inventions
  (`arbiter.INVENTIONS`, gate 5's reading) and a dropped one moved an outcome: then it is retried.

Every attempt counts as a call: at its reported cost, or as a call of unknown cost when it
reported no usage, timed out or failed in transport; never as free.

A kept episode's parts are published, step by step, once it is kept, and the player waits for
the whole episode until the beats stream (the first-playable plan's step 2).
"""

import asyncio
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Literal

from langchain_core.language_models import BaseChatModel
from loguru import logger

from narrative_rogue.arbiter import (
    INVENTIONS,
    ArbiterFailure,
    Encounter,
    Resolution,
    ShownPart,
    parts_of,
    resolve_encounter,
)
from narrative_rogue.engine.retry import is_retryable_error
from narrative_rogue.run.state import Spend

__all__ = [
    "ATTEMPT_TIMEOUT_S",
    "MAX_ATTEMPTS",
    "RETRY_PAUSES_S",
    "ModelFactory",
    "Told",
    "Untold",
    "UntoldKind",
    "tell",
]

MAX_ATTEMPTS = 3
# Seconds one attempt may take; Luna low's slowest whole episode in the bake-off took about 20 s.
ATTEMPT_TIMEOUT_S = 120.0
# Seconds before the attempt after a timeout or transport error: after the first, after the second.
RETRY_PAUSES_S: tuple[float, ...] = (1.0, 2.0)

# The model for one attempt (1-based) at an encounter; None tells it on the live arbiter.
ModelFactory = Callable[[Encounter, int], BaseChatModel]
Publish = Callable[[ShownPart], None]

# Why the last attempt failed: the arbiter's own failure kinds, a timeout, a transport error, two
# or more inventions one of which moved an outcome, or an error that ended the telling at once.
UntoldKind = Literal[
    "refusal",
    "invalid",
    "truncated",
    "rejected",
    "timeout",
    "transport",
    "moved-outcome",
    "error",
]


@dataclass(frozen=True)
class Told:
    """The kept resolution, after how many attempts, and what they all cost."""

    resolution: Resolution
    attempts: int
    spend: Spend


@dataclass(frozen=True)
class Untold:
    """Every attempt failed, or one ended the telling at once: how many were made, what they
    cost, and why the last one failed."""

    attempts: int
    spend: Spend
    failure: UntoldKind


async def tell(
    encounter: Encounter,
    *,
    model_for: ModelFactory | None,
    publish: Publish,
    pauses: Sequence[float] = RETRY_PAUSES_S,
    timeout_s: float = ATTEMPT_TIMEOUT_S,
) -> Told | Untold:
    """Tell `encounter`, retrying as the owner's rule says, and publish the kept episode's parts.

    `model_for` gives each attempt's model, or is None for the live arbiter; `pauses` and
    `timeout_s` default to the game's own, and a simulator may pass none."""
    spend = Spend()
    failure: UntoldKind = "error"
    for attempt in range(1, MAX_ATTEMPTS + 1):
        pause = 0.0
        try:
            model = model_for(encounter, attempt) if model_for else None
            resolution = await asyncio.wait_for(
                resolve_encounter(encounter, chat_model=model), timeout_s
            )
        except TimeoutError:
            spend = spend.plus(Spend.of_call(None))
            failure, pause = "timeout", _pause(pauses, attempt)
        except ArbiterFailure as error:
            spend = spend.plus(Spend.of_call(error.usage))
            failure = error.kind
        except Exception as error:
            spend = spend.plus(Spend.of_call(None))
            if not is_retryable_error(error):
                logger.exception(
                    "Telling {} ended at attempt {}: {}", encounter.challenge.id, attempt, error
                )
                return Untold(attempts=attempt, spend=spend, failure="error")
            failure, pause = "transport", _pause(pauses, attempt)
        else:
            spend = spend.plus(Spend.of_call(resolution.usage))
            if not _moved_by_inventions(resolution):
                for part in parts_of(resolution.episode, resolution.consequences):
                    publish(part)
                return Told(resolution=resolution, attempts=attempt, spend=spend)
            failure = "moved-outcome"
        logger.warning(
            "Telling {} attempt {} of {} failed: {}",
            encounter.challenge.id,
            attempt,
            MAX_ATTEMPTS,
            failure,
        )
        if pause and attempt < MAX_ATTEMPTS:
            await asyncio.sleep(pause)
    return Untold(attempts=MAX_ATTEMPTS, spend=spend, failure=failure)


def _moved_by_inventions(resolution: Resolution) -> bool:
    """Two or more inventions dropped, one of which changed what the encounter gave or took."""
    inventions = [c for c in resolution.corrections if c.kind in INVENTIONS]
    return len(inventions) >= 2 and any(c.moved_outcome for c in inventions)


def _pause(pauses: Sequence[float], attempt: int) -> float:
    """The pause after the `attempt`th, the last one given standing for any later attempt."""
    if not pauses:
        return 0.0
    return pauses[min(attempt, len(pauses)) - 1]
