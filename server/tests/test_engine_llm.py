from typing import Any

import pytest
from langchain_anthropic import ChatAnthropic
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.exceptions import ModelRefusalError, OutputParserException
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable, RunnableLambda
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ValidationError

from narrative_rogue.engine import llm
from narrative_rogue.engine.cost import COST_PER_MILLION, is_priced, tracked_calls
from narrative_rogue.engine.llm import (
    BACKUP_MODEL_CONFIG,
    MODEL_CONFIG,
    LLMRefusal,
    MissingApiKeyError,
    ModelTier,
    Provider,
    StructuredOutputError,
    _effort_kwargs,
    default_effort,
    effort_overrides,
    failure_kind,
    generate_structured,
    get_chat_model,
    model_id,
)

PRICED_FAKE = "fake-priced-model"
FAKE_PRICES = {"input": 1.0, "cache_read": 0.1, "cache_write": 1.25, "output": 4.0}


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------


class Answer(BaseModel):
    text: str


class FakeStructuredModel(BaseChatModel):
    """Answers every call with one scripted raw message and parse outcome, in the
    `{"raw", "parsed", "parsing_error"}` shape `with_structured_output(include_raw=True)` gives.
    The raw message comes from a real chat-model run, so callbacks see it."""

    reply: AIMessage
    parsed: BaseModel | None = None
    parsing_error: Exception | None = None
    calls: int = 0

    @property
    def _llm_type(self) -> str:
        return "fake-structured"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        self.calls += 1
        return ChatResult(generations=[ChatGeneration(message=self.reply)])

    def with_structured_output(
        self, schema: Any, *, include_raw: bool = False, **kwargs: Any
    ) -> Runnable:
        def outcome(raw: BaseMessage) -> dict[str, Any]:
            return {"raw": raw, "parsed": self.parsed, "parsing_error": self.parsing_error}

        return self | RunnableLambda(outcome)


class FakeNamedByModelName(FakeStructuredModel):
    model_name: str = PRICED_FAKE


class FakeNamedByModel(FakeStructuredModel):
    model: str = PRICED_FAKE


def reply(
    response_metadata: dict[str, Any] | None = None,
    *,
    input_tokens: int = 1000,
    output_tokens: int = 300,
    input_details: dict[str, int] | None = None,
    output_details: dict[str, int] | None = None,
) -> AIMessage:
    usage: dict[str, Any] = {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
    }
    if input_details is not None:
        usage["input_token_details"] = input_details
    if output_details is not None:
        usage["output_token_details"] = output_details
    return AIMessage(
        content='{"text": "ok"}',
        usage_metadata=usage,
        response_metadata=response_metadata or {},
    )


@pytest.fixture
def priced_fake(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(COST_PER_MILLION, PRICED_FAKE, FAKE_PRICES)


@pytest.fixture
def api_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")


def built_effort(model: BaseChatModel) -> str | None:
    if isinstance(model, ChatAnthropic):
        return model.effort
    assert isinstance(model, ChatOpenAI)
    return (model.reasoning or {}).get("effort")


def built_name(model: BaseChatModel) -> str:
    if isinstance(model, ChatAnthropic):
        return model.model
    assert isinstance(model, ChatOpenAI)
    return model.model_name


# ---------------------------------------------------------------------------
# Tiers, providers and effort
# ---------------------------------------------------------------------------


def all_configured() -> list[tuple[ModelTier, bool]]:
    return [(tier, False) for tier in MODEL_CONFIG] + [(tier, True) for tier in BACKUP_MODEL_CONFIG]


@pytest.mark.usefixtures("api_keys")
@pytest.mark.parametrize(("tier", "backup"), all_configured())
def test_every_configured_model_is_built_with_its_default_effort_in_its_providers_shape(
    tier: ModelTier, backup: bool
):
    model = get_chat_model(tier, backup=backup)
    # built_effort reads each provider's own field, so a wrong shape reads as no effort.
    assert default_effort(tier, backup)
    assert built_effort(model) == default_effort(tier, backup)
    assert built_name(model) == model_id(tier, backup)


def test_default_models_need_no_anthropic_key(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    for tier in ModelTier:
        get_chat_model(tier)


@pytest.mark.usefixtures("api_keys")
def test_small_tier_backup_is_another_provider_than_its_primary():
    primary = get_chat_model(ModelTier.small)
    backup = get_chat_model(ModelTier.small, backup=True)
    assert type(primary) is not type(backup)


@pytest.mark.usefixtures("api_keys")
def test_tier_without_backup_is_refused():
    with pytest.raises(ValueError, match="No backup model"):
        get_chat_model(ModelTier.large, backup=True)
    with pytest.raises(ValueError, match="No backup model"):
        model_id(ModelTier.large, backup=True)


@pytest.mark.parametrize(
    ("backup", "missing"), [(False, "OPENAI_API_KEY"), (True, "ANTHROPIC_API_KEY")]
)
def test_missing_key_fails_where_the_model_is_built(
    monkeypatch: pytest.MonkeyPatch, backup: bool, missing: str
):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.delenv(missing)
    with pytest.raises(MissingApiKeyError, match=missing):
        get_chat_model(ModelTier.small, backup=backup)


@pytest.mark.parametrize(
    ("provider", "shape"),
    [
        (Provider.anthropic, {"effort": "x-label"}),
        (Provider.openai, {"reasoning": {"effort": "x-label"}}),
    ],
)
def test_effort_kwargs_take_each_providers_shape(provider: Provider, shape: dict[str, Any]):
    assert _effort_kwargs(provider, "x-label") == shape


@pytest.mark.usefixtures("api_keys")
@pytest.mark.parametrize("backup", [False, True])
def test_effort_override_sets_the_built_models_effort(backup: bool):
    default = built_effort(get_chat_model(ModelTier.small, backup=backup))
    other = "low" if default != "low" else "high"
    model = get_chat_model(
        ModelTier.small, backup=backup, **effort_overrides(ModelTier.small, backup, other)
    )
    assert built_effort(model) == other


def test_no_effort_means_no_override():
    assert effort_overrides(ModelTier.small, False, None) == {}
    assert effort_overrides(ModelTier.small, True, None) == {}


# ---------------------------------------------------------------------------
# A call's cost (prices and usage parsing: test_engine_cost.py)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("model_class", "expected_name"),
    [
        (FakeNamedByModelName, PRICED_FAKE),
        (FakeNamedByModel, PRICED_FAKE),
        (FakeStructuredModel, "FakeStructuredModel"),
    ],
)
@pytest.mark.usefixtures("priced_fake")
async def test_an_injected_models_usage_is_logged_under_its_own_name(
    model_class: type[FakeStructuredModel], expected_name: str
):
    model = model_class(reply=reply(), parsed=Answer(text="ok"))
    with tracked_calls() as log:
        await generate_structured("system", "user", Answer, chat_model=model, label="probe")
    (usage,) = log
    assert (usage.model, usage.label) == (expected_name, "probe")
    assert (usage.cost_usd > 0) is is_priced(expected_name)


# ---------------------------------------------------------------------------
# Refusals and unparseable output
# ---------------------------------------------------------------------------

REFUSALS = [
    pytest.param(
        {"finish_reason": "stop"},
        ModelRefusalError(),
        "refusal",
        id="refusal-error-without-normalized-reason",
    ),
    pytest.param(
        {"finish_reason": "refusal", "normalized_finish_reason": "refusal"},
        ValueError("not JSON"),
        "refusal",
        id="anthropic-stop-reason-refusal",
    ),
    pytest.param(
        {"finish_reason": "content_filter", "normalized_finish_reason": "content_filter"},
        None,
        "content_filter",
        id="openai-chat-content-filter",
    ),
    pytest.param(
        {
            "finish_reason": "incomplete",
            "incomplete_details": {"reason": "content_filter"},
            "normalized_finish_reason": "content_filter",
        },
        None,
        "content_filter",
        id="openai-responses-content-filter",
    ),
]


@pytest.mark.parametrize(("metadata", "parsing_error", "stop_reason"), REFUSALS)
async def test_a_refusal_raises_llm_refusal_with_its_stop_reason(
    metadata: dict[str, Any], parsing_error: Exception | None, stop_reason: str
):
    model = FakeNamedByModelName(reply=reply(metadata), parsing_error=parsing_error)
    with pytest.raises(LLMRefusal) as caught:
        await generate_structured("system", "user", Answer, chat_model=model)
    assert caught.value.stop_reason == stop_reason


async def test_a_refusal_is_not_retried():
    model = FakeNamedByModelName(
        reply=reply({"finish_reason": "refusal", "normalized_finish_reason": "refusal"})
    )
    with pytest.raises(LLMRefusal):
        await generate_structured("system", "user", Answer, chat_model=model, max_attempts=3)
    assert model.calls == 1


UNPARSEABLE = [
    pytest.param(
        {"finish_reason": "max_tokens", "normalized_finish_reason": "length"},
        "max_tokens",
        True,
        id="anthropic-max-tokens",
    ),
    pytest.param(
        {"finish_reason": "length", "normalized_finish_reason": "length"},
        "length",
        True,
        id="openai-chat-length",
    ),
    pytest.param(
        {
            "finish_reason": "incomplete",
            "incomplete_details": {"reason": "max_output_tokens"},
            "normalized_finish_reason": "length",
        },
        "max_output_tokens",
        True,
        id="openai-responses-max-output-tokens",
    ),
    pytest.param(
        {"finish_reason": "end_turn", "normalized_finish_reason": "stop"},
        "end_turn",
        False,
        id="complete-but-invalid",
    ),
]


@pytest.mark.parametrize(("metadata", "stop_reason", "truncated"), UNPARSEABLE)
async def test_unparseable_output_raises_structured_output_error_with_stop_reason(
    metadata: dict[str, Any], stop_reason: str, truncated: bool
):
    model = FakeNamedByModelName(reply=reply(metadata), parsing_error=ValueError("not JSON"))
    with pytest.raises(StructuredOutputError) as caught:
        await generate_structured("system", "user", Answer, chat_model=model)
    assert caught.value.stop_reason == stop_reason
    assert caught.value.truncated is truncated


CUT_OFF = [param for param in UNPARSEABLE if param.values[2] is True]


@pytest.mark.parametrize(("metadata", "stop_reason", "truncated"), CUT_OFF)
@pytest.mark.usefixtures("priced_fake")
async def test_a_reply_cut_off_at_the_output_cap_is_truncated_even_when_it_parsed(
    metadata: dict[str, Any], stop_reason: str, truncated: bool
):
    # LangChain's Anthropic parser closes an unterminated string or bracket, so a cut-off
    # reply can validate as a whole one.
    model = FakeNamedByModelName(reply=reply(metadata), parsed=Answer(text="ok"))
    with tracked_calls() as log, pytest.raises(StructuredOutputError) as caught:
        await generate_structured("system", "user", Answer, chat_model=model)
    assert (caught.value.stop_reason, caught.value.truncated) == (stop_reason, truncated)
    assert len(log) == 1, "the cut-off call left no cost entry"


class FakeRaisingModel(FakeNamedByModelName):
    """A model whose call raises `error` from inside the integration."""

    error: Exception

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        raise self.error


def validation_error_of_cut_off_json() -> ValidationError:
    """What the OpenAI SDK raises when it parses a cut-off reply into the output model."""
    try:
        Answer.model_validate_json('{"text": "cut of')
    except ValidationError as error:
        return error
    raise AssertionError("the cut-off JSON validated")


@pytest.mark.parametrize(
    "error",
    [validation_error_of_cut_off_json(), OutputParserException("no JSON in the reply")],
    ids=["validation-error", "output-parser-exception"],
)
async def test_a_reply_the_integration_could_not_parse_is_a_structured_output_error(
    error: Exception,
):
    model = FakeRaisingModel(reply=reply(), error=error)
    with pytest.raises(StructuredOutputError) as caught:
        await generate_structured("system", "user", Answer, chat_model=model)
    assert (caught.value.stop_reason, caught.value.truncated) == (None, False)
    assert caught.value.__cause__ is error


@pytest.mark.parametrize(
    ("error", "kind"),
    [
        (LLMRefusal("Answer", "content_filter"), "refusal"),
        (StructuredOutputError("Answer", "max_output_tokens", truncated=True), "truncated"),
        (StructuredOutputError("Answer", "completed", truncated=False), "invalid"),
        (StructuredOutputError("Answer", None, truncated=False), "invalid"),
    ],
)
def test_each_failed_call_is_of_one_kind(
    error: LLMRefusal | StructuredOutputError, kind: str
):
    assert failure_kind(error) == kind


@pytest.mark.parametrize(
    "error",
    [ConnectionError("no route to the provider"), ValueError("Response resp_1 failed.")],
    ids=["transport", "failed-response"],
)
async def test_any_other_error_from_the_call_propagates_unchanged(error: Exception):
    model = FakeRaisingModel(reply=reply(), error=error)
    with pytest.raises(type(error)) as caught:
        await generate_structured("system", "user", Answer, chat_model=model)
    assert caught.value is error


@pytest.mark.parametrize(
    ("metadata", "error"),
    [
        ({"finish_reason": "refusal", "normalized_finish_reason": "refusal"}, LLMRefusal),
        (
            {"finish_reason": "max_tokens", "normalized_finish_reason": "length"},
            StructuredOutputError,
        ),
    ],
)
@pytest.mark.usefixtures("priced_fake")
async def test_a_failed_call_still_counts_toward_cost(
    metadata: dict[str, Any], error: type[Exception]
):
    model = FakeNamedByModelName(
        reply=reply(metadata, input_tokens=500, output_tokens=8000),
        parsing_error=ValueError("not JSON"),
    )
    with tracked_calls() as log, pytest.raises(error):
        await generate_structured("system", "user", Answer, chat_model=model)
    assert len(log) == 1, "the failed call left no cost entry"
    usage = log[0]
    assert (usage.input_tokens, usage.output_tokens) == (500, 8000)
    assert usage.cost_usd > 0


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------


class RecordingHandler(BaseCallbackHandler):
    def __init__(self) -> None:
        self.model_starts = 0

    def on_chat_model_start(self, serialized: Any, messages: Any, **kwargs: Any) -> None:
        self.model_starts += 1


async def test_callbacks_reach_the_model_run():
    handler = RecordingHandler()
    model = FakeNamedByModelName(reply=reply(), parsed=Answer(text="ok"))
    await generate_structured("system", "user", Answer, chat_model=model, callbacks=[handler])
    assert handler.model_starts == 1


@pytest.mark.parametrize(
    ("stream", "with_callbacks", "streams"),
    [(None, False, True), (None, True, True), (False, False, False), (False, True, False)],
    ids=["default", "default-with-callbacks", "no-stream", "no-stream-with-callbacks"],
)
async def test_a_built_model_streams_unless_told_not_to(
    monkeypatch: pytest.MonkeyPatch, stream: bool | None, with_callbacks: bool, streams: bool
):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    built: list[BaseChatModel] = []
    real_get_chat_model = llm.get_chat_model
    stand_in = FakeNamedByModelName(reply=reply(), parsed=Answer(text="ok"))

    def build_then_stand_in(*args: Any, **kwargs: Any) -> BaseChatModel:
        built.append(real_get_chat_model(*args, **kwargs))
        return stand_in

    monkeypatch.setattr(llm, "get_chat_model", build_then_stand_in)
    handler = RecordingHandler()
    callbacks: list[BaseCallbackHandler] | None = [handler] if with_callbacks else None
    if stream is None:
        await generate_structured("system", "user", Answer, callbacks=callbacks)
    else:
        await generate_structured("system", "user", Answer, callbacks=callbacks, stream=stream)
    (model,) = built
    assert isinstance(model, ChatOpenAI)
    assert model.streaming is streams
    # Callbacks reach the call whether it streams or not.
    assert handler.model_starts == (1 if with_callbacks else 0)
