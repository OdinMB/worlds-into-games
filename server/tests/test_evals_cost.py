"""What a bake-off run will cost, and the hard cap on what it may spend.

The projection multiplies each arm's calls by its tokens per call at the model's price, through
`calculate_cost`, for the grader too, and adds them up; measured output means from an earlier run
stand in for the assumptions. The guard holds each call's worst case before it is made, refuses the
call that could take the run past its cap and every call after it, and settles each reservation to
what the call actually cost."""

import asyncio
import math
from pathlib import Path

import pytest

from narrative_rogue.arbiter.prompt import SYSTEM_PROMPT, render_encounter
from narrative_rogue.engine.cost import COST_PER_MILLION, calculate_cost
from narrative_rogue.engine.llm import ModelTier, Provider
from narrative_rogue.evals.arms import ARMS, Arm
from narrative_rogue.evals.cases import EvalCase, build_encounter, load_cases
from narrative_rogue.evals.cost import (
    ARBITER_VISIBLE_TOKENS,
    GRADER_VISIBLE_TOKENS,
    REASONING_TOKENS,
    BudgetExceeded,
    GraderCalls,
    SpendGuard,
    UnpricedModelError,
    arbiter_input_tokens,
    estimate_tokens,
    measured_output_means,
    project_run_cost,
    require_priced,
    worst_case_usd,
)
from narrative_rogue.evals.measured import TokenCounts
from narrative_rogue.evals.records import CallRecord
from tests.arbiter_support import fixture_content

CASES = Path(__file__).parent / "fixtures" / "cases"
LUNA = {"input": 1.0, "cache_read": 0.1, "cache_write": 1.25, "output": 10.0}
HAIKU = {"input": 2.0, "cache_read": 0.2, "cache_write": 2.5, "output": 20.0}
SOL = {"input": 3.0, "cache_read": 0.3, "cache_write": 3.75, "output": 30.0}


@pytest.fixture
def prices(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(COST_PER_MILLION, "gpt-6-luna", LUNA)
    monkeypatch.setitem(COST_PER_MILLION, "claude-haiku-5-5", HAIKU)
    monkeypatch.setitem(COST_PER_MILLION, "gpt-6-sol", SOL)


def cases() -> list[EvalCase]:
    return load_cases(CASES, fixture_content())


def planned_input(selected: list[EvalCase], repeats: int, reword_repeats: int) -> tuple[int, int]:
    """The calls one arm makes on the cases, and the input tokens they send in all."""
    content = fixture_content()
    calls = tokens = 0
    for case in selected:
        runs = case.runs(repeats=repeats, reword_repeats=reword_repeats)
        calls += runs
        tokens += runs * arbiter_input_tokens(build_encounter(case, content))
    return calls, tokens


# --- token estimates ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "tokens"), [("", 0), ("abcd", 1), ("abcde", 2), ("x" * 4001, 1001)]
)
def test_tokens_are_estimated_as_a_quarter_of_the_characters_rounded_up(
    text: str, tokens: int
) -> None:
    assert estimate_tokens(text) == tokens


def test_an_arbiter_calls_input_is_never_estimated_below_what_it_sends() -> None:
    content = fixture_content()
    for case in cases():
        encounter = build_encounter(case, content)
        assert arbiter_input_tokens(encounter) >= estimate_tokens(
            SYSTEM_PROMPT + render_encounter(encounter)
        )


# --- the projection -------------------------------------------------------------------------------


@pytest.mark.usefixtures("prices")
def test_the_projection_multiplies_calls_by_tokens_at_each_models_price() -> None:
    selected = cases()
    calls, input_tokens = planned_input(selected, repeats=5, reword_repeats=3)
    assert any(not case.scored for case in selected) and any(case.scored for case in selected)
    arms = [ARMS["luna-low"], ARMS["haiku-high"]]

    projection = project_run_cost(
        arms, selected, fixture_content(), repeats=5, reword_repeats=3
    )

    assert [line.name for line in projection.arms] == ["luna-low", "haiku-high"]
    assert projection.grader is None
    for line, arm, price in zip(projection.arms, arms, (LUNA, HAIKU), strict=True):
        output = ARBITER_VISIBLE_TOKENS + REASONING_TOKENS[(arm.provider, arm.effort)]
        expected = (input_tokens * price["input"] + calls * output * price["output"]) / 1e6
        assert line.model == arm.model
        assert line.priced
        assert line.calls == calls
        assert line.input_tokens_per_call == pytest.approx(input_tokens / calls)
        assert line.output_tokens_per_call == output
        assert line.output_source == "assumed"
        assert line.total_usd == pytest.approx(expected)
        assert line.cost_per_call_usd == pytest.approx(expected / calls)
    assert projection.total_usd == pytest.approx(
        math.fsum(line.total_usd for line in projection.arms)
    )


@pytest.mark.usefixtures("prices")
def test_measured_output_means_replace_the_assumptions_for_their_arms() -> None:
    selected = cases()
    calls, input_tokens = planned_input(selected, repeats=2, reword_repeats=1)
    projection = project_run_cost(
        [ARMS["luna-low"], ARMS["luna-high"]],
        selected,
        fixture_content(),
        repeats=2,
        reword_repeats=1,
        measured={"luna-high": 1234.5},
    )
    low, high = projection.arms
    assert low.output_source == "assumed"
    assert high.output_source == "measured"
    assert high.output_tokens_per_call == 1234.5
    expected = (input_tokens * LUNA["input"] + round(1234.5 * calls) * LUNA["output"]) / 1e6
    assert high.total_usd == pytest.approx(expected)


@pytest.mark.usefixtures("prices")
def test_the_grader_line_is_priced_at_its_own_effort_and_counted_in_the_total() -> None:
    grader = GraderCalls(
        model="gpt-6-sol", provider=Provider.openai, effort="high", calls=12,
        input_tokens_per_call=3000,
    )
    projection = project_run_cost(
        [ARMS["luna-medium"]], cases(), fixture_content(), repeats=1, reword_repeats=1,
        grader=grader,
    )
    assert projection.grader is not None
    output = GRADER_VISIBLE_TOKENS + REASONING_TOKENS[(Provider.openai, "high")]
    expected = (12 * 3000 * SOL["input"] + 12 * output * SOL["output"]) / 1e6
    assert projection.grader.calls == 12
    assert projection.grader.output_tokens_per_call == output
    assert projection.grader.total_usd == pytest.approx(expected)
    assert projection.total_usd == pytest.approx(projection.arms[0].total_usd + expected)


@pytest.mark.usefixtures("prices")
def test_an_effort_with_no_assumption_needs_a_measurement() -> None:
    unassumed = Arm("luna-max", ModelTier.small, False, "max", "candidate")
    with pytest.raises(ValueError, match="max"):
        project_run_cost([unassumed], cases(), fixture_content(), repeats=1, reword_repeats=1)
    measured = project_run_cost(
        [unassumed], cases(), fixture_content(), repeats=1, reword_repeats=1,
        measured={"luna-max": 5000.0},
    )
    assert measured.arms[0].output_source == "measured"


def test_an_unpriced_model_projects_no_cost_and_says_it_is_unpriced(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delitem(COST_PER_MILLION, "gpt-6-luna", raising=False)
    projection = project_run_cost(
        [ARMS["luna-low"]], cases(), fixture_content(), repeats=1, reword_repeats=1
    )
    assert not projection.arms[0].priced
    assert projection.total_usd == 0.0


def record(arm: str, model: str, called_model: str, output: int | None) -> CallRecord:
    return CallRecord(
        arm=arm, role="candidate", model=model, called_model=called_model, effort="low",
        prompt_version="v", case="c", category="anchor", repeat=1,
        status="ok" if output is not None else "error", attempts=1,
        tokens=None if output is None else TokenCounts(
            input=10, cache_read=0, cache_write=0, output=output, reasoning=0
        ),
    )


def test_measured_means_come_from_real_calls_that_reported_tokens() -> None:
    records = [
        record("luna-low", "gpt-6-luna", "gpt-6-luna", 1000),
        record("luna-low", "gpt-6-luna", "gpt-6-luna", 2000),
        record("luna-low", "gpt-6-luna", "gpt-6-luna", None),
        record("luna-high", "gpt-6-luna", "gpt-6-luna", 3000),
        # A dry run's fake replies never stand in for a model's.
        record("sol-medium", "gpt-6-sol", "fake-arbiter", 9999),
    ]
    assert measured_output_means(records) == {"luna-low": 1500.0, "luna-high": 3000.0}


# --- unpriced models ------------------------------------------------------------------------------


def test_unpriced_models_are_refused_by_name(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(COST_PER_MILLION, "gpt-6-luna", LUNA)
    require_priced(["gpt-6-luna"])
    with pytest.raises(UnpricedModelError) as caught:
        require_priced(["gpt-6-luna", "mystery-1", "mystery-2", "mystery-1"])
    assert caught.value.models == ("mystery-1", "mystery-2")
    assert "COST_PER_MILLION" in str(caught.value)


# --- the guard ------------------------------------------------------------------------------------


# A price whose cache write is cheaper than uncached input, beside LUNA's, which is dearer.
CHEAP_WRITES = {"input": 1.0, "cache_read": 0.1, "cache_write": 0.5, "output": 10.0}


@pytest.mark.parametrize("price", [LUNA, CHEAP_WRITES], ids=["dear-writes", "cheap-writes"])
def test_a_calls_worst_case_bounds_every_bill_its_input_and_output_cap_can_run_up(
    monkeypatch: pytest.MonkeyPatch, price: dict[str, float]
) -> None:
    monkeypatch.setitem(COST_PER_MILLION, "priced-model", price)
    worst = worst_case_usd("priced-model", 1000, 8000)
    # However the provider splits the input between uncached, cache reads and cache writes (an
    # OpenAI prompt can be written to its cache unasked), and whatever output up to the cap.
    bills = [
        calculate_cost("priced-model", 1000, output, cache_read, cache_write)
        for cache_read, cache_write in [(0, 0), (1000, 0), (0, 1000), (300, 700), (0, 400)]
        for output in (0, 3000, 8000)
    ]
    assert all(bill <= worst or math.isclose(bill, worst) for bill in bills)
    # The bound is the dearest bill, not more.
    assert any(math.isclose(bill, worst) for bill in bills)
    assert worst_case_usd("unpriced-model", 1000, 8000) == 0.0


def test_the_guard_refuses_the_call_that_could_cross_the_cap_and_every_call_after() -> None:
    guard = SpendGuard(cap_usd=1.0)
    guard.reserve(0.4)
    guard.reserve(0.4)
    with pytest.raises(BudgetExceeded):
        guard.reserve(0.4)
    assert guard.stopped
    # Even a call that would fit is not made once the cap has stopped the run.
    with pytest.raises(BudgetExceeded):
        guard.reserve(0.01)
    assert guard.refused == 2
    assert guard.reserved_usd == pytest.approx(0.8)
    assert guard.spent_usd == 0.0


def test_a_call_may_take_the_run_exactly_to_its_cap() -> None:
    guard = SpendGuard(cap_usd=1.0)
    guard.reserve(0.5)
    guard.reserve(0.5)
    assert not guard.stopped
    assert guard.committed_usd == pytest.approx(1.0)


def test_a_reservation_settles_to_the_calls_actual_cost_freeing_the_rest() -> None:
    guard = SpendGuard(cap_usd=1.0)
    held = guard.reserve(0.6)
    guard.settle(held, 0.2)
    assert guard.spent_usd == pytest.approx(0.2)
    assert guard.reserved_usd == 0.0
    guard.reserve(0.8)
    assert guard.committed_usd == pytest.approx(1.0)


def test_a_call_whose_cost_went_unreported_keeps_its_worst_case() -> None:
    guard = SpendGuard(cap_usd=1.0)
    guard.settle(guard.reserve(0.6), None)
    assert guard.spent_usd == 0.0
    assert guard.unknown_usd == pytest.approx(0.6)
    with pytest.raises(BudgetExceeded):
        guard.reserve(0.5)


def test_a_reservation_settles_once() -> None:
    guard = SpendGuard(cap_usd=1.0)
    held = guard.reserve(0.3)
    guard.settle(held, 0.1)
    with pytest.raises(ValueError):
        guard.settle(held, 0.1)
    assert guard.spent_usd == pytest.approx(0.1)


async def test_concurrent_calls_never_hold_more_than_the_cap_and_all_settle() -> None:
    guard = SpendGuard(cap_usd=1.0)
    peak = 0.0

    async def call(actual: float) -> bool:
        nonlocal peak
        await asyncio.sleep(0)
        try:
            held = guard.reserve(0.3)
        except BudgetExceeded:
            return False
        peak = max(peak, guard.committed_usd)
        await asyncio.sleep(0.01)
        guard.settle(held, actual)
        return True

    made = await asyncio.gather(*(call(0.1) for _ in range(10)))
    assert made.count(True) == 3
    assert guard.refused == 7
    assert peak <= guard.cap_usd
    assert guard.spent_usd == pytest.approx(0.3)
    assert guard.reserved_usd == 0.0
