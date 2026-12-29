"""Resolving one encounter end to end through the real `generate_structured` path, with a scripted
provider standing in for the model: a good episode yields a `Resolution` carrying the call's usage
and cost, each failure an `ArbiterFailure` of its kind that still carries them, the consequences
that stand and what follows from them come from the clamped episode, nothing falls back to
another model, and the estimated first beat comes from the stream's timeline and the first beat's
offset."""

import json
from typing import Any

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.messages.ai import UsageMetadata
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable, RunnableLambda
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ValidationError

from tests.arbiter_support import (
    assemble,
    beat,
    broker_setup,
    dune_encounter,
    episode_data,
    fixture_content,
    judged,
    make_episode,
    staged_for,
)
from worlds_into_games.arbiter import ArbiterFailure, resolve_encounter
from worlds_into_games.arbiter.consequences import (
    AppliedConsequence,
    applied_consequences,
    members_lost,
)
from worlds_into_games.arbiter.episode_stream import first_beat_offset
from worlds_into_games.arbiter.prompt import render_encounter, system_prompt
from worlds_into_games.arbiter.resolve import ARBITER_MAX_OUTPUT_TOKENS, estimated_first_beat
from worlds_into_games.engine import llm
from worlds_into_games.engine.cost import (
    COST_PER_MILLION,
    calculate_cost,
    get_cost_log,
    tracked_calls,
)
from worlds_into_games.engine.streaming import StreamTimer

CONTENT = fixture_content()
PAIR = dune_encounter()

SCRIPTED_MODEL = "scripted-arbiter"
PRICES = {"input": 1.0, "cache_read": 0.1, "cache_write": 1.25, "output": 4.0}

# What the integrations report beside a reply, in the Responses API's shape.
COMPLETED: dict[str, Any] = {"finish_reason": "completed", "normalized_finish_reason": "stop"}
REFUSED: dict[str, Any] = {"finish_reason": "completed", "normalized_finish_reason": "refusal"}
CUT_OFF: dict[str, Any] = {
    "finish_reason": "incomplete",
    "incomplete_details": {"reason": "max_output_tokens"},
    "normalized_finish_reason": "length",
}


@pytest.fixture(autouse=True)
def priced_scripted_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(COST_PER_MILLION, SCRIPTED_MODEL, PRICES)


class ScriptedArbiter(BaseChatModel):
    """A stand-in provider that answers every call with one reply and the stop metadata the real
    integrations report beside it, parsed into the bound schema as they parse it. Its usage
    counts one token per character, of the prompt it was sent and of its reply."""

    reply: str
    finish: dict[str, Any] = COMPLETED
    model_name: str = SCRIPTED_MODEL

    @property
    def _llm_type(self) -> str:
        return SCRIPTED_MODEL

    def with_structured_output(
        self, schema: Any, *, include_raw: bool = False, **kwargs: Any
    ) -> Runnable[Any, Any]:
        bound: type[BaseModel] = schema

        def parsed(raw: BaseMessage) -> dict[str, Any]:
            try:
                episode = bound.model_validate_json(str(raw.content))
            except ValidationError as error:
                return {"raw": raw, "parsed": None, "parsing_error": error}
            return {"raw": raw, "parsed": episode, "parsing_error": None}

        return self | RunnableLambda(parsed)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt = "".join(str(message.content) for message in messages)
        usage = UsageMetadata(
            input_tokens=len(prompt),
            output_tokens=len(self.reply),
            total_tokens=len(prompt) + len(self.reply),
        )
        message = AIMessage(
            content=self.reply,
            usage_metadata=usage,
            response_metadata={"model_name": self.model_name, **self.finish},
        )
        return ChatResult(generations=[ChatGeneration(message=message)])


GOOD_REPLY = make_episode().model_dump_json()


def scripted(reply: str = GOOD_REPLY, finish: dict[str, Any] = COMPLETED) -> ScriptedArbiter:
    return ScriptedArbiter(reply=reply, finish=finish)


# --- a resolution ---------------------------------------------------------------------------------


async def test_a_good_episode_yields_a_resolution_with_the_calls_usage_and_cost() -> None:
    resolution = await resolve_encounter(PAIR, chat_model=scripted())
    usage = resolution.usage
    assert usage is not None
    assert usage.model == SCRIPTED_MODEL
    # The call sent the system prompt and this encounter's user message, nothing else.
    assert usage.input_tokens == len(system_prompt(PAIR.setting) + render_encounter(PAIR))
    assert usage.cost_usd > 0
    assert usage.cost_usd == pytest.approx(
        calculate_cost(SCRIPTED_MODEL, usage.input_tokens, usage.output_tokens)
    )
    assert resolution.cost_usd == usage.cost_usd
    assert resolution.corrections == ()
    assert resolution.episode == resolution.raw_episode
    assert resolution.timing.total_s is not None
    assert resolution.timing.total_s >= 0
    # The stand-in does not stream, so nothing was timed inside the call.
    assert resolution.timing.first_token_s is None
    assert resolution.timing.first_text_s is None
    assert resolution.timing.first_beat_s is None
    assert get_cost_log() is None, "the call's cost tracking was left running"


async def test_the_consequences_and_who_is_lost_follow_the_clamped_episode() -> None:
    # A gift for the caravan; a grave pick on Idris with no crossing cost, which the server
    # drops; and a bad wound on Tariq.
    raw = make_episode(
        [
            judged("singing-dune-lulled"),
            judged("singing-dune-whistler-taken", "idris"),
            judged("singing-dune-day-lost", "tariq"),
        ]
    )
    resolution = await resolve_encounter(PAIR, chat_model=scripted(raw.model_dump_json()))
    assert [correction.kind for correction in resolution.corrections] == ["grave_without_cause"]
    assert resolution.consequences == applied_consequences(PAIR, resolution.episode)
    assert resolution.consequences == (
        AppliedConsequence(1, CONTENT.consequences["singing-dune-lulled"], None),
        AppliedConsequence(3, CONTENT.consequences["singing-dune-day-lost"], "tariq"),
    )
    # Taken as the model sent it, the grave pick would have made Idris Lost.
    assert members_lost(PAIR, resolution.raw_episode) == ("idris",)
    assert resolution.members_lost == ()


async def test_what_leaves_the_loadout_follows_the_clamped_episode() -> None:
    # Nadira carries the brass scales, Hasna the blue bead and the salt cake. The long road takes
    # the scales; picked again, it is dropped and takes nothing; the salt cake is spent on the
    # ask, which is no bad consequence.
    setup = broker_setup()
    setup["loadout"]["forward"][1]["items"] = ["blue-bead", "salt-cake"]
    broker = assemble(setup)
    long_road = "salt-pan-broker-long-road"
    data = episode_data(
        [judged(long_road, "brass-scales"), judged(), judged(long_road, "blue-bead")],
        spent=["salt-cake"],
    )
    reply = json.dumps(staged_for(data, broker))
    resolution = await resolve_encounter(broker, chat_model=scripted(reply))
    assert [correction.kind for correction in resolution.corrections] == ["invalid_consequence"]
    assert resolution.items_gone == ("brass-scales", "salt-cake")


async def test_a_cost_tracker_around_the_call_still_sees_its_usage() -> None:
    with tracked_calls() as outer:
        resolution = await resolve_encounter(PAIR, chat_model=scripted())
        with pytest.raises(ArbiterFailure) as caught:
            await resolve_encounter(PAIR, chat_model=scripted(GOOD_REPLY[:100], CUT_OFF))
    assert outer == [resolution.usage, caught.value.usage]


# --- failures -------------------------------------------------------------------------------------


def without_turns() -> str:
    """Complete JSON that misses a required part, so it cannot validate."""
    data = episode_data()
    del data["turns"]
    return json.dumps(data)


def with_a_stranger_in_turn_2() -> str:
    """An episode whose every beat of turn 2 is acted by someone the encounter does not have:
    `enforce` drops them all, and a turn left without beats cannot be repaired."""
    data = episode_data()
    data["turns"][1]["beats"] = [beat("a-stranger-on-the-road")]
    return json.dumps(data)


@pytest.mark.parametrize(
    ("reply", "finish", "kind", "stop_reason"),
    [
        pytest.param("I can't help with that.", REFUSED, "refusal", "refusal", id="refusal"),
        pytest.param(without_turns(), COMPLETED, "invalid", "completed", id="unparseable"),
        pytest.param(
            GOOD_REPLY[: len(GOOD_REPLY) // 2], CUT_OFF, "truncated", "max_output_tokens",
            id="truncated",
        ),
        pytest.param(with_a_stranger_in_turn_2(), COMPLETED, "rejected", None, id="rejected"),
    ],
)  # fmt: skip
async def test_each_failure_is_an_arbiter_failure_of_its_kind_that_still_counts_its_spend(
    reply: str, finish: dict[str, Any], kind: str, stop_reason: str | None
) -> None:
    with pytest.raises(ArbiterFailure) as caught:
        await resolve_encounter(PAIR, chat_model=scripted(reply, finish))
    failure = caught.value
    assert failure.kind == kind
    assert failure.stop_reason == stop_reason
    assert failure.usage is not None
    assert failure.usage.model == SCRIPTED_MODEL
    assert failure.usage.cost_usd > 0
    assert failure.cost_usd == failure.usage.cost_usd
    assert failure.timing.total_s is not None
    # Only an episode that parsed but could not be repaired has one to keep.
    assert (failure.raw_episode is not None) is (kind == "rejected")
    assert get_cost_log() is None


class UnreachableModel(ScriptedArbiter):
    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        raise ConnectionError("no route to the provider")


async def test_a_transport_error_propagates_unchanged() -> None:
    with pytest.raises(ConnectionError, match="no route"):
        await resolve_encounter(PAIR, chat_model=UnreachableModel(reply=GOOD_REPLY))
    assert get_cost_log() is None


async def test_a_refusal_never_falls_back_to_another_model(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_other_model(*args: Any, **kwargs: Any) -> BaseChatModel:
        raise AssertionError("resolve_encounter built a model of its own")

    monkeypatch.setattr(llm, "get_chat_model", no_other_model)
    with pytest.raises(ArbiterFailure) as caught:
        await resolve_encounter(PAIR, chat_model=scripted("I can't help with that.", REFUSED))
    assert caught.value.kind == "refusal"


# --- the model it builds --------------------------------------------------------------------------


async def test_a_model_built_for_the_call_caps_its_output_and_takes_the_effort(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    built: list[BaseChatModel] = []
    real_get_chat_model = llm.get_chat_model

    def build_then_stand_in(*args: Any, **kwargs: Any) -> BaseChatModel:
        built.append(real_get_chat_model(*args, **kwargs))
        return scripted()

    monkeypatch.setattr(llm, "get_chat_model", build_then_stand_in)
    await resolve_encounter(PAIR, effort="low")
    (model,) = built
    assert isinstance(model, ChatOpenAI)
    # What the integration would send: the Responses API's own cap field.
    payload = model._get_request_payload([HumanMessage("probe")])
    assert payload["max_output_tokens"] == ARBITER_MAX_OUTPUT_TOKENS
    assert (model.reasoning or {}).get("effort") == "low"


async def test_a_model_built_for_the_call_makes_one_request_and_leaves_retrying_to_its_caller(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    built: list[BaseChatModel] = []
    real_get_chat_model = llm.get_chat_model

    def build_then_stand_in(*args: Any, **kwargs: Any) -> BaseChatModel:
        built.append(real_get_chat_model(*args, **kwargs))
        return scripted()

    monkeypatch.setattr(llm, "get_chat_model", build_then_stand_in)
    await resolve_encounter(PAIR)
    (model,) = built
    assert isinstance(model, ChatOpenAI)
    # The OpenAI SDK client the integration calls through: it retries nothing itself.
    assert model.root_async_client is not None
    assert model.root_async_client.max_retries == 0


@pytest.mark.parametrize("measure_stream", [True, False])
async def test_a_model_built_for_the_call_streams_only_when_the_stream_is_measured(
    monkeypatch: pytest.MonkeyPatch, measure_stream: bool
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    built: list[BaseChatModel] = []
    real_get_chat_model = llm.get_chat_model

    def build_then_stand_in(*args: Any, **kwargs: Any) -> BaseChatModel:
        built.append(real_get_chat_model(*args, **kwargs))
        return scripted()

    monkeypatch.setattr(llm, "get_chat_model", build_then_stand_in)
    await resolve_encounter(PAIR, measure_stream=measure_stream)
    (model,) = built
    assert isinstance(model, ChatOpenAI)
    assert model.streaming is measure_stream


# --- the estimated first beat ---------------------------------------------------------------------


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def streamed(text: str, cuts: list[tuple[float, int]]) -> StreamTimer:
    """A timer fed `text` in chunks: each (time, end) sends the text up to `end` at that time."""
    clock = FakeClock()
    timer = StreamTimer(clock=clock)
    start = 0
    for at, end in cuts:
        clock.now = at
        timer.on_llm_new_token(text[start:end])
        start = end
    return timer


def test_the_first_beat_is_timed_where_the_streamed_text_closes_it() -> None:
    text = make_episode().model_dump_json()
    offset = first_beat_offset(text)
    assert offset is not None
    before, after = offset - 40, offset + 60
    timer = streamed(text, [(1.0, before), (2.0, after), (3.0, len(text))])
    # The beat closed 40 of the second chunk's 100 characters in.
    assert estimated_first_beat(timer) == pytest.approx(1.0 + 40 / 100)


def test_without_a_closed_first_beat_there_is_no_estimate() -> None:
    text = make_episode().model_dump_json()
    offset = first_beat_offset(text)
    assert offset is not None
    assert estimated_first_beat(streamed(text, [(1.0, offset - 1)])) is None
    assert estimated_first_beat(streamed(text, [])) is None
