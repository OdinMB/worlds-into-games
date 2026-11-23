"""LLM wrapper — thin layer over LangChain for structured output generation."""

import contextvars
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, cast

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from loguru import logger
from pydantic import BaseModel, SecretStr

from narrative_rogue.settings import get_settings

# ---------------------------------------------------------------------------
# Model tiers
# ---------------------------------------------------------------------------


class ModelTier(StrEnum):
    """Model size tiers. The game runs only on the small tier."""

    small = "small"
    medium = "medium"
    large = "large"


class Provider(StrEnum):
    anthropic = "anthropic"
    openai = "openai"


# The arbiter is the only in-run LLM work and stays on the small tier
# (concept/decisions.md, "Q8 Locality" and "Arbiter model").
#
# Effort is always set explicitly. On ChatAnthropic `effort` sets
# `output_config.effort` (Haiku 5.5, Sonnet 5.5 and Opus 5.5 default to medium);
# on ChatOpenAI `reasoning={"effort": ...}` routes the call to the Responses API
# (GPT-6 defaults to medium). The two providers' labels do not mean the same
# spend: at equal cost Haiku low competes with Luna high. Both efforts below are
# provisional until the arbiter bake-off picks the cheapest setting that passes.
MODEL_CONFIG: dict[ModelTier, dict[str, Any]] = {
    # Primary arbiter.
    ModelTier.small: {
        "provider": Provider.anthropic,
        "model": "claude-haiku-5-5",
        "kwargs": {"effort": "medium"},
    },
    # Reference only; the game does not use these tiers.
    ModelTier.medium: {
        "provider": Provider.anthropic,
        "model": "claude-sonnet-5-5",
        "kwargs": {"effort": "medium"},
    },
    ModelTier.large: {
        "provider": Provider.anthropic,
        "model": "claude-opus-5-5",
        "kwargs": {"effort": "high"},
    },
}

# Backup arbiter, used when the primary refuses or its provider is down.
# Anthropic does not reroute a refusal, so the caller routes it here.
BACKUP_MODEL_CONFIG: dict[ModelTier, dict[str, Any]] = {
    ModelTier.small: {
        "provider": Provider.openai,
        "model": "gpt-6-luna",
        "kwargs": {"reasoning": {"effort": "high"}},
    },
}

# TODO: Fill from the list prices behind
# D:\projects\narrative-rogue\DOCS\2026-11-22_narrative-rogue-arbiter-models.md
# (USD per million tokens, standard tier). Until then every call is costed at 0.0.
COST_PER_MILLION: dict[str, dict[str, float]] = {
    # "claude-haiku-5-5": {"input": 0.00, "output": 0.00},
    # "gpt-6-luna": {"input": 0.00, "output": 0.00},
}


def _model_config(tier: ModelTier, backup: bool) -> dict[str, Any]:
    if not backup:
        return MODEL_CONFIG[tier]
    if tier not in BACKUP_MODEL_CONFIG:
        raise ValueError(f"No backup model configured for tier {tier}")
    return BACKUP_MODEL_CONFIG[tier]


# ---------------------------------------------------------------------------
# Cost tracking
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LLMUsage:
    """Token usage and cost for a single LLM call."""

    model: str
    input_tokens: int
    output_tokens: int
    reasoning_tokens: int
    cost_usd: float
    label: str


def calculate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate USD cost from token counts and model pricing."""
    pricing = COST_PER_MILLION.get(model)
    if pricing is None:
        return 0.0
    return (input_tokens / 1_000_000 * pricing["input"]) + (
        output_tokens / 1_000_000 * pricing["output"]
    )


_cost_log_var: contextvars.ContextVar[list[LLMUsage] | None] = contextvars.ContextVar(
    "cost_log", default=None
)


def start_cost_tracking() -> contextvars.Token[list[LLMUsage] | None]:
    """Start cost tracking for the current context. Returns a reset token."""
    return _cost_log_var.set([])


def stop_cost_tracking(token: contextvars.Token[list[LLMUsage] | None]) -> None:
    """Reset cost tracking to its state before start_cost_tracking was called."""
    _cost_log_var.reset(token)


def get_cost_log() -> list[LLMUsage] | None:
    """Get the current cost log, or None if tracking is not active."""
    return _cost_log_var.get(None)


# ---------------------------------------------------------------------------
# Model construction
# ---------------------------------------------------------------------------


def get_chat_model(
    tier: ModelTier = ModelTier.small,
    *,
    backup: bool = False,
    **overrides: Any,
) -> BaseChatModel:
    """
    Get a configured chat model instance for the given tier.

    Args:
        tier: Model size tier (small/medium/large).
        backup: Use the tier's backup model (another provider) instead of its primary.
        **overrides: Additional kwargs passed to the model constructor,
                     overriding tier defaults (e.g., effort="low", timeout).

    Returns:
        Configured chat model instance.
    """
    config = _model_config(tier, backup)
    kwargs = {**config.get("kwargs", {}), **overrides}
    settings = get_settings()

    if config["provider"] == Provider.anthropic:
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set")
        return ChatAnthropic(
            model_name=config["model"], api_key=SecretStr(settings.anthropic_api_key), **kwargs
        )

    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not set")
    return ChatOpenAI(
        model=config["model"], api_key=SecretStr(settings.openai_api_key), **kwargs
    )


# ---------------------------------------------------------------------------
# Structured output generation
# ---------------------------------------------------------------------------


async def generate_structured[T: BaseModel](
    system_prompt: str,
    user_prompt: str,
    output_model: type[T],
    *,
    chat_model: BaseChatModel | None = None,
    tier: ModelTier = ModelTier.small,
    backup: bool = False,
    label: str = "",
    validator: Callable[[T], str | None] | None = None,
    max_attempts: int = 1,
    **model_overrides: Any,
) -> T:
    """
    Generate a structured Pydantic output from an LLM call.

    This is the single entry point for all LLM interactions. It handles:
    - Model construction from tier config (or accepts an injected model)
    - Structured output parsing via .with_structured_output()
    - Validation with retry (appends correction context on failure)
    - Cost tracking via contextvars
    - Logging of all calls and errors

    Args:
        system_prompt: The system message.
        user_prompt: The user/human message.
        output_model: Pydantic model class to parse the output into.
        chat_model: Optional pre-configured model (for DI/testing).
        tier: Model tier when constructing a default model.
        backup: Use the tier's backup model instead of its primary.
        label: Human-readable label for cost tracking logs.
        validator: Optional callback — returns None if valid, or error string.
                   On failure, retries with correction context.
        max_attempts: Max attempts when validator is provided (default 1).
        **model_overrides: Extra kwargs for get_chat_model() (e.g., effort="low").

    Returns:
        An instance of output_model parsed from the LLM response.
    """
    model_is_ours = chat_model is None
    model_name: str | None = _model_config(tier, backup)["model"] if model_is_ours else None

    lbl = label or output_model.__name__
    logger.debug(
        "LLM call: label={} model={} tier={} output={}",
        lbl, model_name or "injected", tier, output_model.__name__,
    )

    if chat_model is None:
        chat_model = get_chat_model(tier, backup=backup, **model_overrides)

    structured_model = chat_model.with_structured_output(
        output_model, include_raw=True, method="json_schema"
    )

    corrections: list[str] = []

    for attempt in range(1, max_attempts + 1):
        current_user_prompt = user_prompt
        if corrections:
            correction_block = "\n".join(
                f"- Attempt {i + 1}: {c}" for i, c in enumerate(corrections)
            )
            current_user_prompt += (
                f"\n\nCORRECTION — your previous attempt(s) were rejected:\n"
                f"{correction_block}\n"
                f"Fix these issues in your response."
            )

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=current_user_prompt),
        ]

        try:
            result = await structured_model.ainvoke(messages)
        except Exception:
            logger.exception(
                "LLM call failed: label={} model={} output={}",
                lbl, model_name or "injected", output_model.__name__,
            )
            raise

        # Extract parsed output and raw message
        parsed: T | None = None
        raw_msg: Any = None

        if isinstance(result, dict):
            parsed = result.get("parsed")
            raw_msg = result.get("raw")
        else:
            parsed = result  # type: ignore[assignment]

        _track_cost(model_name, raw_msg, lbl)

        if parsed is None:
            parsing_error = (
                result.get("parsing_error") if isinstance(result, dict) else None
            )
            logger.warning(
                "LLM returned no structured output for {} (attempt {}): parsing_error={}",
                output_model.__name__, attempt, parsing_error,
            )
            if attempt < max_attempts:
                error_detail = str(parsing_error) if parsing_error else "unknown"
                corrections.append(
                    f"Response could not be parsed into the required format: {error_detail}"
                )
                continue
            raise ValueError(
                f"LLM returned no structured output for {output_model.__name__}"
            )

        # Run validator if provided
        if validator is not None:
            error = validator(parsed)
            if error is not None:
                corrections.append(error)
                if attempt < max_attempts:
                    logger.warning(
                        "Validation failed for {} (attempt {}): {}",
                        lbl, attempt, error,
                    )
                    continue
                raise ValueError(
                    f"Validation failed for {output_model.__name__} after"
                    f" {max_attempts} attempts: {corrections[-1]}"
                )

        return cast(T, parsed)

    raise RuntimeError("generate_structured loop exited unexpectedly")  # pragma: no cover


def _track_cost(model_name: str | None, raw_msg: Any, label: str) -> None:
    """Append cost entry if tracking is active and usage metadata is available."""
    cost_log = _cost_log_var.get(None)
    if cost_log is None or model_name is None or raw_msg is None:
        return
    usage_meta = getattr(raw_msg, "usage_metadata", None)
    if not usage_meta:
        return
    input_tokens = usage_meta.get("input_tokens", 0)
    output_tokens = usage_meta.get("output_tokens", 0)
    details = usage_meta.get("output_token_details", {}) or {}
    reasoning_tokens = details.get("reasoning", 0)
    cost = calculate_cost(model_name, input_tokens, output_tokens)

    usage = LLMUsage(
        model=model_name,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        reasoning_tokens=reasoning_tokens,
        cost_usd=cost,
        label=label,
    )
    cost_log.append(usage)

    logger.info(
        "LLM [{}] {}: {} in / {} out ({} reasoning) — ${:.6f}",
        model_name, usage.label,
        input_tokens, output_tokens, reasoning_tokens, cost,
    )
