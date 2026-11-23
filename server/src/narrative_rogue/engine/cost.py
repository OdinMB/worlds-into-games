"""Cost accounting for model calls: the verified prices, each call's usage and cost as its reply
reports them, and `tracked_calls`, which collects the calls made inside it.

`generate_structured` hands every reply to `track_usage`, which logs the call's tokens and cost
and adds them to the innermost tracking running. A caller that needs its own calls' usage wraps
them in `tracked_calls()`; on exit the calls also reach any tracking around it, so nested and
concurrent callers each see their own calls and an outer tracker sees them all.
"""

import contextvars
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

from loguru import logger

__all__ = [
    "COST_PER_MILLION",
    "LLMUsage",
    "calculate_cost",
    "get_cost_log",
    "is_priced",
    "track_usage",
    "tracked_calls",
]

# USD per million tokens, standard tier, from official list prices only. A model without a
# verified price stays out: it is costed at 0.0 and can never run paid (is_priced). `input`
# is the uncached rate. Reasoning and thinking tokens are billed as output on both providers
# and are already inside LangChain's output_tokens. A prompt beyond an entry's scope is billed
# at a higher rate than this table holds.
COST_PER_MILLION: dict[str, dict[str, float]] = {
    # https://developers.openai.com/api/docs/pricing, checked 2026-11-23. Prompts up to 272K
    # input tokens; cache_write is the default 30-minute write tier.
    "gpt-6-luna": {"input": 0.10, "cache_read": 0.01, "cache_write": 0.125, "output": 0.50},
    # https://developers.openai.com/api/docs/pricing, checked 2026-11-23. Prompts up to 272K
    # input tokens; cache_write is the default 30-minute write tier.
    "gpt-6-sol": {"input": 2.00, "cache_read": 0.20, "cache_write": 2.50, "output": 10.00},
    # https://platform.claude.com/docs/en/about-claude/pricing, checked 2026-11-23. Prompts up
    # to 100K tokens; cache_write is the 5-minute cache write.
    "claude-haiku-5-5": {
        "input": 0.10,
        "cache_read": 0.01,
        "cache_write": 0.125,
        "output": 0.50,
    },
}


def is_priced(model: str) -> bool:
    """Whether the model has a verified price; an unpriced model must never run paid."""
    return model in COST_PER_MILLION


def calculate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
    cache_read_tokens: int = 0,
    cache_write_tokens: int = 0,
) -> float:
    """USD cost of one call. `input_tokens` is the total, cache reads and writes included, as
    both providers' LangChain usage reports it, so each cached token is charged once, at its
    cache rate. An unpriced model costs 0.0."""
    pricing = COST_PER_MILLION.get(model)
    if pricing is None:
        return 0.0
    uncached = max(input_tokens - cache_read_tokens - cache_write_tokens, 0)
    return (
        uncached * pricing["input"]
        + cache_read_tokens * pricing["cache_read"]
        + cache_write_tokens * pricing["cache_write"]
        + output_tokens * pricing["output"]
    ) / 1_000_000


@dataclass(frozen=True)
class LLMUsage:
    """Token usage and cost for a single LLM call. `input_tokens` includes the cache reads and
    writes; `output_tokens` includes the reasoning tokens."""

    model: str
    input_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    output_tokens: int
    reasoning_tokens: int
    cost_usd: float
    label: str


# langchain_anthropic reports a cache write as `cache_creation`, or, when the API splits it by
# lifetime, as these two counts with `cache_creation` set to 0. Both are priced at the 5-minute
# write rate: nothing in this project writes 1-hour cache entries.
_CACHE_WRITES_BY_LIFETIME = ("ephemeral_5m_input_tokens", "ephemeral_1h_input_tokens")


def _cache_write_tokens(input_details: Mapping[str, Any]) -> int:
    return input_details.get("cache_creation") or sum(
        input_details.get(key) or 0 for key in _CACHE_WRITES_BY_LIFETIME
    )


def _usage_from_message(model: str, raw_msg: Any, label: str) -> LLMUsage | None:
    """Read a raw reply's LangChain usage_metadata, or None when it carries none."""
    usage_meta = getattr(raw_msg, "usage_metadata", None)
    if not usage_meta:
        return None
    input_tokens = usage_meta.get("input_tokens", 0)
    output_tokens = usage_meta.get("output_tokens", 0)
    input_details = usage_meta.get("input_token_details") or {}
    cache_read_tokens = input_details.get("cache_read") or 0
    cache_write_tokens = _cache_write_tokens(input_details)
    reasoning_tokens = (usage_meta.get("output_token_details") or {}).get("reasoning") or 0
    return LLMUsage(
        model=model,
        input_tokens=input_tokens,
        cache_read_tokens=cache_read_tokens,
        cache_write_tokens=cache_write_tokens,
        output_tokens=output_tokens,
        reasoning_tokens=reasoning_tokens,
        cost_usd=calculate_cost(
            model, input_tokens, output_tokens, cache_read_tokens, cache_write_tokens
        ),
        label=label,
    )


# The innermost tracking running in this context: the list its calls are collected in.
_cost_log_var: contextvars.ContextVar[list[LLMUsage] | None] = contextvars.ContextVar(
    "cost_log", default=None
)


@contextmanager
def tracked_calls() -> Iterator[list[LLMUsage]]:
    """Collect the usage of every call made inside, in the list yielded. On exit, also when the
    body raises, tracking returns to what it was before, and the calls collected are handed on
    to the tracking around this one, if any."""
    outer = _cost_log_var.get(None)
    calls: list[LLMUsage] = []
    token = _cost_log_var.set(calls)
    try:
        yield calls
    finally:
        _cost_log_var.reset(token)
        if outer is not None:
            outer.extend(calls)


def get_cost_log() -> list[LLMUsage] | None:
    """The innermost running tracking's list, or None when no tracking is running."""
    return _cost_log_var.get(None)


def track_usage(model: str, raw_msg: Any, label: str) -> LLMUsage | None:
    """Log one call's usage and cost under `model`, and add it to the running tracking, if any.
    None when the raw reply carries no usage: its cost is unknown, and nothing is tracked."""
    usage = _usage_from_message(model, raw_msg, label)
    if usage is None:
        return None
    cost_log = _cost_log_var.get(None)
    if cost_log is not None:
        cost_log.append(usage)
    logger.info(
        "LLM [{}] {}: {} in ({} cache read, {} cache write) / {} out ({} reasoning) — ${:.6f}",
        usage.model, usage.label, usage.input_tokens, usage.cache_read_tokens,
        usage.cache_write_tokens, usage.output_tokens, usage.reasoning_tokens, usage.cost_usd,
    )
    return usage
