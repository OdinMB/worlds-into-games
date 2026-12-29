"""`generate_structured` over the real ChatOpenAI integration (Responses API), with canned HTTP
replies in place of the provider: a reply cut off at the output cap is a `StructuredOutputError`,
never an episode and never a transport error, and a streamed one has its usage tracked.

The fakes in test_engine_llm.py hand `generate_structured` a parse outcome; these run the
integration's own request, transport and parsing code, where a cut-off reply slips through: the
OpenAI SDK parses it unstreamed and raises. The model is built by `generate_structured` itself, so
its default streaming is what is tested. No test reaches the provider: every request is answered
by httpx's mock transport."""

import json
from typing import Any

import httpx
import pytest
from pydantic import BaseModel, ValidationError

from worlds_into_games.engine.cost import tracked_calls
from worlds_into_games.engine.llm import (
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
def placeholder_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")


def event_stream(events: list[dict[str, Any]]) -> str:
    """Server-sent events as the provider sends them: each event's type, then its JSON."""
    return "".join(f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events)


def streams(request: httpx.Request) -> bool:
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


@pytest.mark.parametrize("stream", [True, False])
async def test_every_request_tells_openai_to_store_nothing(stream: bool) -> None:
    bodies: list[dict[str, Any]] = []

    def answer(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return openai_cut_off(request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(answer))
    with pytest.raises(StructuredOutputError):
        await generate_structured("system", "user", Answer, stream=stream, http_async_client=client)
    (body,) = bodies
    assert body["store"] is False
    assert bool(body.get("stream")) is stream
