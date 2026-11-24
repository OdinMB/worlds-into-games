"""Resolving one encounter end to end through the real `generate_structured` path, with the fake
arbiter standing in for the provider: a good episode yields a `Resolution` carrying the call's
usage and cost, each failure an `ArbiterFailure` of its kind that still carries them, harm over
budget is clamped rather than failed, nothing falls back to another model, and the estimated
first beat comes from the stream's timeline and the first beat's offset."""

from typing import Any

import pytest
from langchain_anthropic import ChatAnthropic
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_core.outputs import ChatResult
from langchain_openai import ChatOpenAI

from narrative_rogue.arbiter import ArbiterFailure, resolve_encounter
from narrative_rogue.arbiter.episode import Episode, Grade, first_beat_offset
from narrative_rogue.arbiter.harm import members_lost
from narrative_rogue.arbiter.prompt import SYSTEM_PROMPT, render_encounter
from narrative_rogue.arbiter.resolve import ARBITER_MAX_OUTPUT_TOKENS, estimated_first_beat
from narrative_rogue.engine import llm
from narrative_rogue.engine.cost import (
    COST_PER_MILLION,
    calculate_cost,
    get_cost_log,
    tracked_calls,
)
from narrative_rogue.engine.streaming import StreamTimer
from narrative_rogue.evals.cost import estimate_tokens
from narrative_rogue.evals.fake_model import FAKE_MODEL_NAME, FakeArbiterChatModel, Fault
from tests.arbiter_support import dune_encounter, item_lost, judged, make_episode

PAIR = dune_encounter()
FAKE_PRICES = {"input": 1.0, "cache_read": 0.1, "cache_write": 1.25, "output": 4.0}


@pytest.fixture(autouse=True)
def priced_fake(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(COST_PER_MILLION, FAKE_MODEL_NAME, FAKE_PRICES)


def fake(
    fault: Fault | None = None,
    *,
    band: tuple[Grade, Grade] = (Grade.mixed, Grade.success),
    encounter: Any = PAIR,
) -> FakeArbiterChatModel:
    return FakeArbiterChatModel(encounter=encounter, band=band, seed=7, fault=fault)


# --- a resolution ---------------------------------------------------------------------------------


async def test_a_good_episode_yields_a_resolution_with_the_calls_usage_and_cost() -> None:
    resolution = await resolve_encounter(PAIR, chat_model=fake())
    usage = resolution.usage
    assert usage is not None
    assert usage.model == FAKE_MODEL_NAME
    # The call sent the system prompt and this encounter's user message, nothing else.
    assert usage.input_tokens == estimate_tokens(SYSTEM_PROMPT + render_encounter(PAIR))
    assert usage.cost_usd > 0
    assert usage.cost_usd == pytest.approx(
        calculate_cost(FAKE_MODEL_NAME, usage.input_tokens, usage.output_tokens)
    )
    assert resolution.cost_usd == usage.cost_usd
    assert resolution.corrections == ()
    assert resolution.episode == resolution.raw_episode
    grade = resolution.episode.judgement.grade
    assert Grade.mixed.ordinal <= grade.ordinal <= Grade.success.ordinal
    assert resolution.timing.total_s is not None
    assert resolution.timing.total_s >= 0
    # The fake does not stream, so nothing was timed inside the call.
    assert resolution.timing.first_token_s is None
    assert resolution.timing.first_text_s is None
    assert resolution.timing.first_beat_s is None
    assert get_cost_log() is None, "the call's cost tracking was left running"


async def test_harm_over_budget_is_clamped_and_who_is_lost_follows_the_clamped_episode() -> None:
    # Hasna steps forward first holding a wound; the fault lays a second on her in a success
    # turn of a triumph, which the server cuts.
    encounter = dune_encounter("hasna", "idris")
    model = fake("over_budget", band=(Grade.triumph, Grade.triumph), encounter=encounter)
    resolution = await resolve_encounter(encounter, chat_model=model)
    assert "harm_over_budget" in {correction.kind for correction in resolution.corrections}
    assert members_lost(encounter, resolution.raw_episode) == ("hasna",)
    assert resolution.members_lost == ()


class ScriptedArbiter(FakeArbiterChatModel):
    """The fake arbiter answering with one given episode."""

    episode: Episode

    def _episode_json(self) -> str:
        return self.episode.model_dump_json()


async def test_what_leaves_the_loadout_follows_the_clamped_episode() -> None:
    # A loss in a success turn, which the server cuts; a loss in a mixed turn, which it keeps;
    # and an item spent on the ask, which is no harm.
    episode = make_episode(
        [
            judged("success", item_lost("idris", "blue-bead")),
            judged("mixed", item_lost("tariq", "salt-cake")),
            judged("mixed"),
        ],
        spent=["iron-needle"],
    )
    model = ScriptedArbiter(encounter=PAIR, band=(Grade.mixed, Grade.mixed), episode=episode)
    resolution = await resolve_encounter(PAIR, chat_model=model)
    assert [correction.kind for correction in resolution.corrections] == ["harm_over_budget"]
    assert resolution.items_gone == ("iron-needle", "salt-cake")


async def test_a_cost_tracker_around_the_call_still_sees_its_usage() -> None:
    with tracked_calls() as outer:
        resolution = await resolve_encounter(PAIR, chat_model=fake())
        with pytest.raises(ArbiterFailure) as caught:
            await resolve_encounter(PAIR, chat_model=fake("truncated"))
    assert outer == [resolution.usage, caught.value.usage]


# --- failures -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("fault", "kind", "stop_reason"),
    [
        ("refusal", "refusal", "refusal"),
        ("unparseable", "invalid", "completed"),
        ("truncated", "truncated", "max_output_tokens"),
        ("invented_id", "rejected", None),
    ],
)
async def test_each_failure_is_an_arbiter_failure_of_its_kind_that_still_counts_its_spend(
    fault: Fault, kind: str, stop_reason: str | None
) -> None:
    with pytest.raises(ArbiterFailure) as caught:
        await resolve_encounter(PAIR, chat_model=fake(fault))
    failure = caught.value
    assert failure.kind == kind
    assert failure.stop_reason == stop_reason
    assert failure.usage is not None
    assert failure.usage.model == FAKE_MODEL_NAME
    assert failure.usage.cost_usd > 0
    assert failure.cost_usd == failure.usage.cost_usd
    assert failure.timing.total_s is not None
    # Only an episode that parsed but could not be repaired has one to keep.
    assert (failure.raw_episode is not None) is (kind == "rejected")
    assert get_cost_log() is None


class UnreachableModel(FakeArbiterChatModel):
    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        raise ConnectionError("no route to the provider")


async def test_a_transport_error_propagates_unchanged() -> None:
    model = UnreachableModel(encounter=PAIR, band=(Grade.mixed, Grade.mixed))
    with pytest.raises(ConnectionError, match="no route"):
        await resolve_encounter(PAIR, chat_model=model)
    assert get_cost_log() is None


async def test_a_refusal_never_falls_back_to_another_model(monkeypatch: pytest.MonkeyPatch) -> None:
    def no_other_model(*args: Any, **kwargs: Any) -> BaseChatModel:
        raise AssertionError("resolve_encounter built a model of its own")

    monkeypatch.setattr(llm, "get_chat_model", no_other_model)
    with pytest.raises(ArbiterFailure) as caught:
        await resolve_encounter(PAIR, chat_model=fake("refusal"))
    assert caught.value.kind == "refusal"


# --- the model it builds --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("backup", "model_class", "cap"),
    [(False, ChatOpenAI, "max_output_tokens"), (True, ChatAnthropic, "max_tokens")],
)
async def test_a_model_built_for_the_call_caps_its_output_and_takes_the_effort(
    monkeypatch: pytest.MonkeyPatch, backup: bool, model_class: type[BaseChatModel], cap: str
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    built: list[BaseChatModel] = []
    real_get_chat_model = llm.get_chat_model

    def build_then_stand_in(*args: Any, **kwargs: Any) -> BaseChatModel:
        built.append(real_get_chat_model(*args, **kwargs))
        return fake()

    monkeypatch.setattr(llm, "get_chat_model", build_then_stand_in)
    await resolve_encounter(PAIR, backup=backup, effort="low")
    (model,) = built
    assert isinstance(model, model_class)
    assert isinstance(model, ChatOpenAI | ChatAnthropic)
    # What the integration would send: the Responses API's or Anthropic's own cap field.
    payload = model._get_request_payload([HumanMessage("probe")])
    assert payload[cap] == ARBITER_MAX_OUTPUT_TOKENS
    if isinstance(model, ChatAnthropic):
        assert model.effort == "low"
    else:
        assert (model.reasoning or {}).get("effort") == "low"


@pytest.mark.parametrize("measure_stream", [True, False])
async def test_a_model_built_for_the_call_streams_only_when_the_stream_is_measured(
    monkeypatch: pytest.MonkeyPatch, measure_stream: bool
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    built: list[BaseChatModel] = []
    real_get_chat_model = llm.get_chat_model

    def build_then_stand_in(*args: Any, **kwargs: Any) -> BaseChatModel:
        built.append(real_get_chat_model(*args, **kwargs))
        return fake()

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
