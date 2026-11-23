"""The one gateway for model calls: which model a tier names, building it, making one structured
call, and how that call failed. What a call costs is `engine.cost`'s."""

from collections.abc import Callable, Mapping
from enum import StrEnum
from typing import Any, Literal, cast

from langchain_anthropic import ChatAnthropic
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.exceptions import ModelRefusalError, OutputParserException
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from loguru import logger
from pydantic import BaseModel, SecretStr, ValidationError

from narrative_rogue.engine.cost import track_usage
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


def _effort_kwargs(provider: Provider, effort: str) -> dict[str, Any]:
    """The model-constructor kwargs that set `effort` in the provider's own shape."""
    if provider == Provider.anthropic:
        # ChatAnthropic: `effort` sets output_config.effort (low, medium, high).
        return {"effort": effort}
    # ChatOpenAI: `reasoning` also routes the call to the Responses API
    # (none, low, medium, high, xhigh, max).
    return {"reasoning": {"effort": effort}}


# GPT-6 Luna on the small tier is the arbiter, the only in-run model work, and every default
# path runs on OpenAI alone: nothing needs ANTHROPIC_API_KEY unless a caller asks for
# backup=True (concept/decisions.md, "Q8 Locality" and "Arbiter model").
#
# OpenAI lists no dated snapshot for gpt-6-luna or gpt-6-sol (the model pages' "Snapshots"
# sections name only the alias, checked 2026-11-23), so the aliases are used. When the model
# behind an alias shifts, the arbiter bake-off's case set is the regression check.
#
# Effort is always set explicitly: get_chat_model builds each entry's effort into its provider's
# shape (_effort_kwargs). The two providers' labels do not mean the same spend: at equal cost
# Haiku low competes with Luna high. Every effort here is provisional until the arbiter bake-off
# picks the cheapest setting that passes.
MODEL_CONFIG: dict[ModelTier, dict[str, Any]] = {
    # The arbiter.
    ModelTier.small: {"provider": Provider.openai, "model": "gpt-6-luna", "effort": "high"},
    # The bake-off's reference arm ("is the tier the limit?"); the game does not use it.
    ModelTier.medium: {"provider": Provider.openai, "model": "gpt-6-sol", "effort": "medium"},
    # The bake-off's grader; the game does not use it.
    ModelTier.large: {"provider": Provider.openai, "model": "gpt-6-sol", "effort": "high"},
}

# The small tier's backup on the other provider, used only when a caller passes backup=True:
# the bake-off's haiku arms, and later the game's API, which routes a refusal here by calling
# again with backup=True. generate_structured never falls back on its own.
BACKUP_MODEL_CONFIG: dict[ModelTier, dict[str, Any]] = {
    ModelTier.small: {
        "provider": Provider.anthropic,
        "model": "claude-haiku-5-5",
        "effort": "medium",
    },
}


def _model_config(tier: ModelTier, backup: bool) -> dict[str, Any]:
    if not backup:
        return MODEL_CONFIG[tier]
    if tier not in BACKUP_MODEL_CONFIG:
        raise ValueError(f"No backup model configured for tier {tier}")
    return BACKUP_MODEL_CONFIG[tier]


def model_id(tier: ModelTier, backup: bool = False) -> str:
    """The model id a tier (or its backup) is built with, which is also its key for prices."""
    return _model_config(tier, backup)["model"]


def model_provider(tier: ModelTier, backup: bool = False) -> Provider:
    """The provider a tier (or its backup) runs on."""
    return _model_config(tier, backup)["provider"]


def default_effort(tier: ModelTier, backup: bool = False) -> str:
    """The effort label a tier (or its backup) is built with when none is given."""
    return _model_config(tier, backup)["effort"]


def effort_overrides(tier: ModelTier, backup: bool, effort: str | None) -> dict[str, Any]:
    """get_chat_model overrides that set `effort` on this tier's model; none for None."""
    if effort is None:
        return {}
    return _effort_kwargs(_model_config(tier, backup)["provider"], effort)


# ---------------------------------------------------------------------------
# Failures of a structured call
# ---------------------------------------------------------------------------


class LLMRefusal(Exception):
    """The model declined to produce the output. Retrying the same request rarely helps; a
    caller may call again with backup=True. `stop_reason` is `refusal` or `content_filter`."""

    def __init__(self, output_name: str, stop_reason: str) -> None:
        super().__init__(f"Model refused to produce {output_name} (stop reason: {stop_reason})")
        self.stop_reason = stop_reason


class StructuredOutputError(ValueError):
    """The reply could not be used as the output model: it did not parse, or it stopped at the
    output-token limit (`truncated`), even where the integration repaired it into something
    that parses. `stop_reason` is the provider's own (e.g. `max_tokens`, `length`,
    `max_output_tokens`), or None when the reply failed inside the integration."""

    def __init__(self, output_name: str, stop_reason: str | None, truncated: bool) -> None:
        super().__init__(
            f"LLM gave no usable structured output for {output_name}"
            f" (stop reason: {stop_reason}, truncated: {truncated})"
        )
        self.stop_reason = stop_reason
        self.truncated = truncated


# How a structured call failed: the model refused, its reply was cut off at the output cap, or
# its reply did not parse.
CallFailureKind = Literal["refusal", "truncated", "invalid"]


def failure_kind(error: LLMRefusal | StructuredOutputError) -> CallFailureKind:
    """The kind of a failed structured call, as callers record it."""
    if isinstance(error, LLMRefusal):
        return "refusal"
    return "truncated" if error.truncated else "invalid"


# Both integrations normalize the provider's stop reason into `normalized_finish_reason`:
# Anthropic's `refusal` and OpenAI's refusal field become `refusal`, a content filter stays
# `content_filter`, and every output-token limit becomes `length`.
_REFUSAL_REASONS = frozenset({"refusal", "content_filter"})


def _response_metadata(raw_msg: Any) -> Mapping[str, Any]:
    metadata = getattr(raw_msg, "response_metadata", None)
    return metadata if isinstance(metadata, Mapping) else {}


def _refusal_reason(metadata: Mapping[str, Any], parsing_error: object) -> str | None:
    """Why the model refused, or None when it did not."""
    normalized = metadata.get("normalized_finish_reason")
    if normalized in _REFUSAL_REASONS:
        return str(normalized)
    if isinstance(parsing_error, ModelRefusalError):
        return "refusal"
    return None


def _stop_reason(metadata: Mapping[str, Any]) -> str | None:
    """The provider's own stop reason. The Responses API reports its status (`incomplete`) as
    finish_reason, so its incomplete_details reason (`max_output_tokens`) is preferred."""
    details = metadata.get("incomplete_details")
    if isinstance(details, Mapping) and details.get("reason"):
        return str(details["reason"])
    reason = metadata.get("finish_reason")
    return str(reason) if reason else None


def _as_cause(error: object) -> BaseException | None:
    return error if isinstance(error, BaseException) else None


def _unusable_reply_correction(truncated: bool, parsing_error: object) -> str:
    """What the next attempt is told about a reply that could not be used."""
    if truncated:
        return "Response was cut off at the output token limit before it was complete."
    error_detail = str(parsing_error) if parsing_error else "unknown"
    return f"Response could not be parsed into the required format: {error_detail}"


# ---------------------------------------------------------------------------
# Model construction
# ---------------------------------------------------------------------------


class MissingApiKeyError(RuntimeError):
    """The key a model's provider needs is not set, so the model cannot be built."""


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
                     overriding tier defaults (e.g., effort_overrides(...), timeout).

    Returns:
        Configured chat model instance.

    Raises:
        MissingApiKeyError: The provider's key is not set.
    """
    config = _model_config(tier, backup)
    provider: Provider = config["provider"]
    kwargs = {**_effort_kwargs(provider, config["effort"]), **overrides}
    settings = get_settings()

    if provider == Provider.anthropic:
        if not settings.anthropic_api_key:
            raise MissingApiKeyError("ANTHROPIC_API_KEY is not set")
        return ChatAnthropic(
            model_name=config["model"], api_key=SecretStr(settings.anthropic_api_key), **kwargs
        )

    if not settings.openai_api_key:
        raise MissingApiKeyError("OPENAI_API_KEY is not set")
    return ChatOpenAI(
        model=config["model"], api_key=SecretStr(settings.openai_api_key), **kwargs
    )


def _model_name_of(chat_model: BaseChatModel) -> str:
    """The name a model's usage is logged and priced under: ChatOpenAI's `model_name`,
    ChatAnthropic's `model`, or else the class name (never priced)."""
    for attribute in ("model_name", "model"):
        name = getattr(chat_model, attribute, None)
        if isinstance(name, str) and name:
            return name
    return type(chat_model).__name__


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
    callbacks: list[BaseCallbackHandler] | None = None,
    stream: bool = True,
    **model_overrides: Any,
) -> T:
    """
    Generate a structured Pydantic output from an LLM call.

    This is the single entry point for all LLM interactions. It handles:
    - Model construction from tier config (or accepts an injected model)
    - Structured output parsing via .with_structured_output()
    - Validation with retry (appends correction context on failure)
    - Cost tracking through `engine.cost`, for failed calls too
    - Logging of all calls and errors

    Args:
        system_prompt: The system message.
        user_prompt: The user/human message.
        output_model: Pydantic model class to parse the output into.
        chat_model: Optional pre-configured model (for DI/testing). Its usage is tracked
                    under its own model name.
        tier: Model tier when constructing a default model.
        backup: Use the tier's backup model instead of its primary.
        label: Human-readable label for cost tracking logs.
        validator: Optional callback — returns None if valid, or error string.
                   On failure, retries with correction context.
        max_attempts: Max attempts for unusable output or a failed validator (default 1).
        callbacks: Callback handlers for the call; token callbacks fire only when it streams.
        stream: Whether a model built here streams (the default). Streaming is how a reply
                cut off at the output cap still reports its usage and stop reason: unstreamed,
                the OpenAI SDK parses the reply itself and raises on a cut-off one. An
                injected model streams only if it was built to.
        **model_overrides: Extra kwargs for get_chat_model() (e.g., effort_overrides(...)).

    Returns:
        An instance of output_model parsed from the LLM response.

    Raises:
        LLMRefusal: The model refused; never retried.
        StructuredOutputError: No attempt produced output that parsed, or the reply was cut
            off at the output cap, even where the integration repaired it into something that
            parses.
        ValueError: The validator still failed after max_attempts.
    """
    if chat_model is None:
        chat_model = get_chat_model(
            tier, backup=backup, **{"streaming": stream, **model_overrides}
        )
    model_name = _model_name_of(chat_model)
    config: RunnableConfig | None = {"callbacks": callbacks} if callbacks else None

    lbl = label or output_model.__name__
    logger.debug(
        "LLM call: label={} model={} output={}", lbl, model_name, output_model.__name__
    )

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
            result = await structured_model.ainvoke(messages, config=config)
        except (ValidationError, OutputParserException) as unparsed:
            # Raised inside the integration, before LangChain hands back the reply: unstreamed,
            # the OpenAI SDK parses the reply into the output model itself whatever its status,
            # so a cut-off reply raises here, and its usage and stop reason are lost with it.
            logger.warning(
                "LLM reply for {} failed to parse inside the integration, so its cost is"
                " unreported: label={} model={}: {}",
                output_model.__name__, lbl, model_name, unparsed,
            )
            result = {"raw": None, "parsed": None, "parsing_error": unparsed}
        except Exception:
            logger.exception(
                "LLM call failed: label={} model={} output={}",
                lbl, model_name, output_model.__name__,
            )
            raise

        parsed: T | None
        raw_msg: Any
        parsing_error: object
        if isinstance(result, dict):
            parsed = result.get("parsed")
            raw_msg = result.get("raw")
            parsing_error = result.get("parsing_error")
        else:
            parsed, raw_msg, parsing_error = cast(T, result), None, None

        # Before any failure is raised: a failed call's tokens are spent all the same.
        track_usage(model_name, raw_msg, lbl)
        metadata = _response_metadata(raw_msg)

        refusal = _refusal_reason(metadata, parsing_error)
        if refusal is not None:
            logger.warning(
                "LLM refused {} (stop reason {}): label={} model={}",
                output_model.__name__, refusal, lbl, model_name,
            )
            raise LLMRefusal(output_model.__name__, refusal) from _as_cause(parsing_error)

        # A reply cut off at the output cap is never used, even when it parsed: LangChain's
        # Anthropic parser closes an unterminated string or bracket, so a cut-off reply can
        # validate as a whole one.
        truncated = metadata.get("normalized_finish_reason") == "length"
        if parsed is None or truncated:
            stop_reason = _stop_reason(metadata)
            logger.warning(
                "LLM gave no usable {} (attempt {}, stop reason {}, truncated {}):"
                " parsing_error={}",
                output_model.__name__, attempt, stop_reason, truncated, parsing_error,
            )
            if attempt < max_attempts:
                corrections.append(_unusable_reply_correction(truncated, parsing_error))
                continue
            raise StructuredOutputError(
                output_model.__name__, stop_reason, truncated
            ) from _as_cause(parsing_error)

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

        return parsed

    raise RuntimeError("generate_structured loop exited unexpectedly")  # pragma: no cover
