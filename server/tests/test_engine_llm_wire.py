"""`generate_structured` over the real ChatOpenAI (Responses API) and ChatAnthropic integrations,
with canned HTTP replies in place of the providers: a reply cut off at the output cap is a
`StructuredOutputError`, never an episode and never a transport error, and a streamed one has its
usage tracked.

The fakes in test_engine_llm.py hand `generate_structured` a parse outcome; these run each
integration's own request, transport and parsing code, where a cut-off reply slips through: the
OpenAI SDK parses it unstreamed and raises, and LangChain's Anthropic parser closes its JSON so it
validates. The model is built by `generate_structured` itself, so its default streaming is what
is tested. No test reaches a provider: every request is answered by a mock transport, httpx's for
the OpenAI SDK and httpx2's for the Anthropic SDK, which runs on httpx2 (installed with it)."""

import json
from typing import Any

import httpx
import httpx2
import pytest
from pydantic import BaseModel, ValidationError

from narrative_rogue.engine.cost import tracked_calls
from narrative_rogue.engine.llm import (
    ModelTier,
    StructuredOutputError,
    generate_structured,
    model_id,
)


class Answer(BaseModel):
    text: str


# Cut off inside a string: closing the string and the object gives a valid Answer.
CUT_OFF_JSON = '{"text": "the dune hums back at the ca'

INPUT_TOKENS, CACHED_TOKENS, OUTPUT_TOKENS, REASONING_TOKENS = 1200, 200, 8000, 7600
SSE_HEADERS = {"content-type": "text/event-stream"}


@pytest.fixture(autouse=True)
def placeholder_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")


def event_stream(events: list[dict[str, Any]]) -> str:
    """Server-sent events as both providers send them: each event's type, then its JSON."""
    return "".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events)


def streams(request: httpx.Request | httpx2.Request) -> bool:
    return bool(json.loads(request.content).get("stream"))


# --- OpenAI, Responses API ------------------------------------------------------------------------


def openai_cut_off_response() -> dict[str, Any]:
    """A Responses API reply stopped at max_output_tokens partway through its JSON."""
    return {
        "id": "resp_cut",
        "object": "response",
        "created_at": 1_700_000_000,
        "status": "incomplete",
        "incomplete_details": {"reason": "max_output_tokens"},
        "error": None,
        "model": model_id(ModelTier.small),
        "output": [
            {"type": "reasoning", "id": "rs_1", "summary": []},
            {
                "type": "message",
                "id": "msg_1",
                "status": "incomplete",
                "role": "assistant",
                "content": [{"type": "output_text", "text": CUT_OFF_JSON, "annotations": []}],
            },
        ],
        "parallel_tool_calls": True,
        "tool_choice": "auto",
        "tools": [],
        "text": {
            "format": {
                "type": "json_schema",
                "name": "Answer",
                "strict": True,
                "schema": Answer.model_json_schema(),
            }
        },
        "usage": {
            "input_tokens": INPUT_TOKENS,
            "input_tokens_details": {"cached_tokens": CACHED_TOKENS},
            "output_tokens": OUTPUT_TOKENS,
            "output_tokens_details": {"reasoning_tokens": REASONING_TOKENS},
            "total_tokens": INPUT_TOKENS + OUTPUT_TOKENS,
        },
    }


def openai_cut_off(request: httpx.Request) -> httpx.Response:
    """The cut-off reply, streamed or whole as the request asks."""
    assert request.url.path.endswith("/responses")
    response = openai_cut_off_response()
    if not streams(request):
        return httpx.Response(200, json=response)
    started = {**response, "status": "in_progress", "incomplete_details": None, "output": []}
    half = len(CUT_OFF_JSON) // 2
    deltas = [
        {
            "type": "response.output_text.delta",
            "sequence_number": number,
            "item_id": "msg_1",
            "output_index": 1,
            "content_index": 0,
            "delta": delta,
            "logprobs": [],
        }
        for number, delta in ((1, CUT_OFF_JSON[:half]), (2, CUT_OFF_JSON[half:]))
    ]
    events = [
        {"type": "response.created", "sequence_number": 0, "response": started},
        *deltas,
        {"type": "response.incomplete", "sequence_number": 3, "response": response},
    ]
    return httpx.Response(200, headers=SSE_HEADERS, text=event_stream(events))


def openai_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(openai_cut_off))


async def test_an_openai_reply_cut_off_while_streaming_is_truncated_with_its_usage_tracked():
    with tracked_calls() as log, pytest.raises(StructuredOutputError) as caught:
        await generate_structured("system", "user", Answer, http_async_client=openai_client())
    assert (caught.value.stop_reason, caught.value.truncated) == ("max_output_tokens", True)
    (usage,) = log
    assert usage.model == model_id(ModelTier.small)
    assert (usage.input_tokens, usage.cache_read_tokens) == (INPUT_TOKENS, CACHED_TOKENS)
    assert (usage.output_tokens, usage.reasoning_tokens) == (OUTPUT_TOKENS, REASONING_TOKENS)
    assert usage.cost_usd > 0


async def test_an_openai_reply_cut_off_without_streaming_is_a_structured_output_error():
    # Unstreamed, the OpenAI SDK parses the cut-off text into the output model itself and
    # raises before LangChain sees the reply, its stop reason or its usage.
    with pytest.raises(StructuredOutputError) as caught:
        await generate_structured(
            "system", "user", Answer, stream=False, http_async_client=openai_client()
        )
    assert (caught.value.stop_reason, caught.value.truncated) == (None, False)
    assert isinstance(caught.value.__cause__, ValidationError)


# --- Anthropic, Messages API ----------------------------------------------------------------------


def anthropic_usage(output_tokens: int) -> dict[str, Any]:
    return {
        "input_tokens": INPUT_TOKENS,
        "output_tokens": output_tokens,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0,
    }


def anthropic_cut_off(request: httpx2.Request) -> httpx2.Response:
    """A Messages API reply stopped at max_tokens partway through its JSON, streamed or whole as
    the request asks."""
    assert request.url.path.endswith("/messages")
    message = {
        "id": "msg_cut",
        "type": "message",
        "role": "assistant",
        "model": model_id(ModelTier.small, backup=True),
        "content": [{"type": "text", "text": CUT_OFF_JSON}],
        "stop_reason": "max_tokens",
        "stop_sequence": None,
        "usage": anthropic_usage(OUTPUT_TOKENS),
    }
    if not streams(request):
        return httpx2.Response(200, json=message)
    half = len(CUT_OFF_JSON) // 2
    started = {**message, "content": [], "stop_reason": None, "usage": anthropic_usage(1)}
    events = event_stream(
        [
            {"type": "message_start", "message": started},
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {"type": "text", "text": ""},
            },
            *(
                {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {"type": "text_delta", "text": text},
                }
                for text in (CUT_OFF_JSON[:half], CUT_OFF_JSON[half:])
            ),
            {"type": "content_block_stop", "index": 0},
            # The final usage is cumulative, input included; LangChain reads it from here.
            {
                "type": "message_delta",
                "delta": {"stop_reason": "max_tokens", "stop_sequence": None},
                "usage": anthropic_usage(OUTPUT_TOKENS),
            },
            {"type": "message_stop"},
        ]
    )
    return httpx2.Response(200, headers=SSE_HEADERS, text=events)


@pytest.fixture
def anthropic_transport(monkeypatch: pytest.MonkeyPatch) -> None:
    """ChatAnthropic takes no client of ours: its async http client comes from this factory."""

    def mocked(*, base_url: str | None, **kwargs: Any) -> httpx2.AsyncClient:
        return httpx2.AsyncClient(
            base_url=base_url or "https://api.anthropic.com",
            transport=httpx2.MockTransport(anthropic_cut_off),
        )

    monkeypatch.setattr(
        "langchain_anthropic.chat_models._get_default_async_httpx_client", mocked
    )


@pytest.mark.usefixtures("anthropic_transport")
@pytest.mark.parametrize("stream", [True, False], ids=["streamed", "unstreamed"])
async def test_an_anthropic_reply_cut_off_with_repairable_json_is_truncated(stream: bool):
    # The fixture holds what the guard is for: JSON that validates once its string and object
    # are closed, as LangChain's partial-JSON parser closes them.
    assert Answer.model_validate(json.loads(CUT_OFF_JSON + '"}'))
    with tracked_calls() as log, pytest.raises(StructuredOutputError) as caught:
        await generate_structured("system", "user", Answer, backup=True, stream=stream)
    assert (caught.value.stop_reason, caught.value.truncated) == ("max_tokens", True)
    (usage,) = log
    assert (usage.input_tokens, usage.output_tokens) == (INPUT_TOKENS, OUTPUT_TOKENS)
    assert usage.cost_usd > 0
