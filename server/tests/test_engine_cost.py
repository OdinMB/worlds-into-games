"""Cost accounting for model calls: prices without double counting cached tokens, each call's
usage read from its reply, and `tracked_calls`, which collects the calls made inside it and hands
them on to any tracking around it, also when its body raises and across concurrent tasks."""

import asyncio
from typing import Any

import pytest
from langchain_core.messages import AIMessage

from worlds_into_games.engine.cost import (
    COST_PER_MILLION,
    LLMUsage,
    calculate_cost,
    get_cost_log,
    is_priced,
    track_usage,
    tracked_calls,
)

PRICED_FAKE = "fake-priced-model"
FAKE_PRICES = {"input": 1.0, "cache_read": 0.1, "cache_write": 1.25, "output": 4.0}


@pytest.fixture
def priced_fake(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(COST_PER_MILLION, PRICED_FAKE, FAKE_PRICES)


def raw_reply(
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
    return AIMessage(content="{}", usage_metadata=usage)


def tracked(label: str) -> LLMUsage:
    """Track one call's usage under `label`, as generate_structured does for each call."""
    usage = track_usage(PRICED_FAKE, raw_reply(), label)
    assert usage is not None
    return usage


# --- prices ---------------------------------------------------------------------------------------


@pytest.mark.usefixtures("priced_fake")
def test_cost_without_cache_prices_input_and_output():
    assert calculate_cost(PRICED_FAKE, 1_000_000, 1_000_000) == pytest.approx(1.0 + 4.0)


@pytest.mark.usefixtures("priced_fake")
def test_cache_reads_and_writes_are_priced_at_their_rates_and_not_charged_twice():
    # 1M input tokens of which 400K were read from cache and 100K written to it.
    cost = calculate_cost(
        PRICED_FAKE, 1_000_000, 0, cache_read_tokens=400_000, cache_write_tokens=100_000
    )
    assert cost == pytest.approx(0.5 * 1.0 + 0.4 * 0.1 + 0.1 * 1.25)


@pytest.mark.usefixtures("priced_fake")
def test_cache_counts_above_the_input_never_make_a_negative_charge():
    cost = calculate_cost(PRICED_FAKE, 100, 0, cache_read_tokens=80, cache_write_tokens=80)
    assert cost == pytest.approx((80 * 0.1 + 80 * 1.25) / 1_000_000)


def test_an_unpriced_model_costs_nothing_and_is_not_priced():
    assert calculate_cost("no-such-model", 1_000_000, 1_000_000, 10, 10) == 0.0
    assert not is_priced("no-such-model")


@pytest.mark.usefixtures("priced_fake")
def test_a_model_with_prices_is_priced():
    assert is_priced(PRICED_FAKE)


# --- a call's usage -------------------------------------------------------------------------------


@pytest.mark.usefixtures("priced_fake")
def test_usage_is_read_from_usage_metadata_with_cache_and_reasoning():
    reply = raw_reply(
        input_tokens=1000,
        output_tokens=300,
        input_details={"cache_read": 200, "cache_creation": 100},
        output_details={"reasoning": 120},
    )
    usage = track_usage(PRICED_FAKE, reply, "probe")
    assert usage is not None
    assert (usage.input_tokens, usage.cache_read_tokens, usage.cache_write_tokens) == (
        1000,
        200,
        100,
    )
    assert (usage.output_tokens, usage.reasoning_tokens) == (300, 120)
    assert usage.label == "probe"
    assert usage.cost_usd == pytest.approx(calculate_cost(PRICED_FAKE, 1000, 300, 200, 100))


def test_anthropic_cache_writes_split_by_lifetime_are_counted():
    # langchain_anthropic zeroes `cache_creation` when it reports the 5m/1h split instead.
    reply = raw_reply(
        input_details={
            "cache_creation": 0,
            "ephemeral_5m_input_tokens": 60,
            "ephemeral_1h_input_tokens": 40,
        }
    )
    usage = track_usage(PRICED_FAKE, reply, "probe")
    assert usage is not None
    assert usage.cache_write_tokens == 100


def test_a_reply_without_usage_is_not_tracked():
    with tracked_calls() as calls:
        assert track_usage(PRICED_FAKE, AIMessage(content="{}"), "probe") is None
        assert track_usage(PRICED_FAKE, None, "probe") is None
    assert calls == []


# --- tracking -------------------------------------------------------------------------------------


@pytest.mark.usefixtures("priced_fake")
def test_calls_made_inside_are_collected_and_tracking_ends_on_exit():
    assert get_cost_log() is None
    with tracked_calls() as calls:
        first, second = tracked("first"), tracked("second")
        assert get_cost_log() is calls
    assert calls == [first, second]
    assert get_cost_log() is None
    # Outside any tracking a call is logged and returned, and collected nowhere.
    tracked("untracked")
    assert calls == [first, second]


@pytest.mark.usefixtures("priced_fake")
def test_a_nested_trackers_calls_reach_the_tracking_around_it():
    with tracked_calls() as outer:
        before = tracked("before")
        with tracked_calls() as inner:
            nested = tracked("nested")
        assert inner == [nested]
        after = tracked("after")
    assert outer == [before, nested, after]


@pytest.mark.usefixtures("priced_fake")
def test_a_nested_trackers_calls_reach_the_tracking_around_it_when_its_body_raises():
    spent: list[LLMUsage] = []
    with tracked_calls() as outer:
        with pytest.raises(ConnectionError), tracked_calls():
            spent.append(tracked("failed midway"))
            raise ConnectionError("the call after it failed")
        assert get_cost_log() is outer
    assert spent and outer == spent


@pytest.mark.usefixtures("priced_fake")
async def test_concurrent_trackers_each_keep_their_own_calls_and_all_reach_the_outer_one():
    async def call(label: str) -> tuple[list[LLMUsage], LLMUsage]:
        with tracked_calls() as own:
            await asyncio.sleep(0)
            usage = tracked(label)
            await asyncio.sleep(0)
        return own, usage

    with tracked_calls() as outer:
        results = await asyncio.gather(*(call(f"task {n}") for n in range(4)))
    for own, usage in results:
        assert own == [usage]
    assert sorted(u.label for u in outer) == sorted(usage.label for _, usage in results)
