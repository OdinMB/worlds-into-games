"""Running arms x cases x repeats: every call goes through the spend guard, which stops scheduling
calls once the next one could take the run past its cap; a paid run refuses an unpriced model or a
missing key before any call; each call is classified by how it ended and appended to calls.jsonl as
it finishes, its cost counted whether it succeeded or failed; and a dry run needs no keys.

No test reaches a provider: the API keys are removed from the environment for every test here, and
the dry run's fake arbiter stands in for the model at the network's edge."""

import asyncio
import math
from pathlib import Path
from typing import Any

import pytest
from langchain_core.messages import BaseMessage
from langchain_core.outputs import ChatResult

from tests.arbiter_support import fixture_content
from tests.evals_support import WatchedGuard
from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.arbiter.resolve import ARBITER_MAX_OUTPUT_TOKENS
from worlds_into_games.engine.cost import COST_PER_MILLION
from worlds_into_games.engine.llm import MissingApiKeyError, Provider, model_id
from worlds_into_games.evals.arms import ARMS, DEFAULT_ARMS, Arm, select_arms
from worlds_into_games.evals.capped_call import CallLimits
from worlds_into_games.evals.cases import EvalCase, build_encounter, load_cases
from worlds_into_games.evals.cost import (
    SpendGuard,
    UnpricedModelError,
    arbiter_input_tokens,
    worst_case_usd,
)
from worlds_into_games.evals.fake_model import FAKE_MODEL_NAME, FakeArbiterChatModel, Fault
from worlds_into_games.evals.gates import accepted_on_every_turn
from worlds_into_games.evals.measured import read_records
from worlds_into_games.evals.picks import PickKind, TurnPick
from worlds_into_games.evals.records import CallRecord
from worlds_into_games.evals.runner import (
    PlannedCall,
    RunResult,
    fake_model_for,
    plan_calls,
    run_bakeoff,
)

CASES = Path(__file__).parent / "fixtures" / "cases"
# A price for the fake, so a dry run spends and the guard has something to hold.
FAKE_PRICES = {"input": 100.0, "cache_read": 10.0, "cache_write": 125.0, "output": 100.0}
FAST = CallLimits(concurrency=4, rpm=50, call_timeout_s=5.0, max_attempts=3, retry_base_delay_s=0)


@pytest.fixture(autouse=True)
def no_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.fixture
def priced_fake(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(COST_PER_MILLION, FAKE_MODEL_NAME, FAKE_PRICES)


def read_calls(path: Path) -> list[CallRecord]:
    return read_records(path, CallRecord)


def cases(*ids: str) -> list[EvalCase]:
    loaded = {case.id: case for case in load_cases(CASES, fixture_content())}
    return [loaded[case_id] for case_id in ids]


async def run(
    tmp_path: Path,
    arms: list[Arm],
    selected: list[EvalCase],
    *,
    dry_run: bool = True,
    guard: SpendGuard | None = None,
    repeats: int = 1,
    reword_repeats: int = 1,
    limits: CallLimits = FAST,
    fakes: Any = fake_model_for,
) -> RunResult:
    return await run_bakeoff(
        arms,
        selected,
        fixture_content(),
        calls_path=tmp_path / "run" / "calls.jsonl",
        guard=guard or SpendGuard(cap_usd=5.0),
        dry_run=dry_run,
        repeats=repeats,
        reword_repeats=reword_repeats,
        limits=limits,
        measure_stream=False,
        fake_models=fakes,
    )


class Unreachable(FakeArbiterChatModel):
    """A provider the connection never reaches."""

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        raise ConnectionError("connection reset by peer")


class Hanging(FakeArbiterChatModel):
    """A provider that never answers."""

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        await asyncio.sleep(60)
        raise AssertionError("the call should have timed out")


def arbiter_worst_case(encounter: Encounter) -> float:
    """The worst case the guard holds for one dry-run call on `encounter`."""
    return worst_case_usd(
        FAKE_MODEL_NAME, arbiter_input_tokens(encounter), ARBITER_MAX_OUTPUT_TOKENS
    )


def faulty(faults: dict[int, Fault | type[FakeArbiterChatModel]]) -> Any:
    """A dry run's model source that ends each repeat as `faults` says (a fault, or a model class
    that fails in transport), and answers well otherwise."""

    def build(call: PlannedCall, encounter: Encounter) -> FakeArbiterChatModel:
        fault = faults.get(call.repeat)
        if isinstance(fault, type):
            return fault(encounter=encounter, expect=call.case.expect, seed=call.repeat)
        return FakeArbiterChatModel(
            encounter=encounter, expect=call.case.expect, seed=call.repeat, fault=fault
        )

    return build


# --- arms and the plan ----------------------------------------------------------------------------


def test_the_default_arms_run_on_openai_alone() -> None:
    assert select_arms(None) == [ARMS[name] for name in DEFAULT_ARMS]
    assert {ARMS[name].provider for name in DEFAULT_ARMS} == {Provider.openai}


def test_an_unknown_arm_is_refused_by_name() -> None:
    with pytest.raises(ValueError, match="luna-ultra"):
        select_arms(["luna-low", "luna-ultra"])


def test_calls_are_planned_repeat_by_repeat_so_a_capped_run_covers_every_arm_alike() -> None:
    arms = [ARMS["luna-low"], ARMS["luna-high"]]
    selected = cases("broker-full-measure", "dune-pair-answers-shuffled")
    plan = plan_calls(arms, selected, repeats=2, reword_repeats=1)
    assert [call.index for call in plan] == list(range(1, len(plan) + 1))
    assert [(call.repeat, call.case.id, call.arm.name) for call in plan] == [
        (1, "broker-full-measure", "luna-low"),
        (1, "broker-full-measure", "luna-high"),
        (1, "dune-pair-answers-shuffled", "luna-low"),
        (1, "dune-pair-answers-shuffled", "luna-high"),
        (2, "broker-full-measure", "luna-low"),
        (2, "broker-full-measure", "luna-high"),
    ]


def test_the_dry_runs_fake_meets_the_cases_expectation_seeded_per_arm_case_and_repeat() -> None:
    arms = [ARMS["luna-low"], ARMS["luna-high"]]
    selected = cases("broker-full-measure", "broker-lone-scales")
    plan = plan_calls(arms, selected, repeats=2, reword_repeats=1)
    content = fixture_content()
    fakes = [fake_model_for(call, build_encounter(call.case, content)) for call in plan]
    assert all(fake.expect == call.case.expect for fake, call in zip(fakes, plan, strict=True))
    assert len({fake.seed for fake in fakes}) == len(plan)
    again = fake_model_for(plan[0], build_encounter(plan[0].case, content))
    assert again.seed == fakes[0].seed


# --- a dry run ------------------------------------------------------------------------------------


async def test_a_dry_run_calls_every_chosen_arm_on_the_fake_with_no_keys(tmp_path: Path) -> None:
    arms = list(ARMS.values())
    selected = cases("broker-full-measure", "dune-pair-answers-shuffled")
    result = await run(tmp_path, arms, selected, repeats=2, reword_repeats=1)

    expected = {(arm.name, case.id, repeat) for arm in arms for case in selected
                for repeat in range(1, case.runs(repeats=2, reword_repeats=1) + 1)}
    assert {(r.arm, r.case, r.repeat) for r in result.records} == expected
    assert result.planned == len(expected)
    assert result.not_run == ()
    for record in result.records:
        arm = ARMS[record.arm]
        assert record.status == "ok"
        assert record.called_model == FAKE_MODEL_NAME
        assert (record.model, record.role, record.effort) == (arm.model, arm.role, arm.effort)
        case = next(case for case in selected if case.id == record.case)
        assert record.category == case.category
        # The fixture cases' expectations can be met, so the fake meets them on every turn.
        assert record.picks is not None
        assert accepted_on_every_turn(record.picks, case.expect), record.picks


async def test_a_dry_run_is_not_held_to_the_providers_rate_limit(tmp_path: Path) -> None:
    slow = CallLimits(concurrency=1, rpm=1, call_timeout_s=5.0, max_attempts=1)
    selected = cases("broker-full-measure")
    result = await asyncio.wait_for(
        run(tmp_path, [ARMS["luna-low"]], selected, repeats=3, limits=slow), timeout=20
    )
    assert len(result.records) == 3


async def test_each_call_is_appended_to_calls_jsonl_as_it_finishes_and_reads_back(
    tmp_path: Path,
) -> None:
    calls_path = tmp_path / "run" / "calls.jsonl"
    lines_seen: list[int] = []

    def counting(call: PlannedCall, encounter: Encounter) -> FakeArbiterChatModel:
        lines_seen.append(len(read_calls(calls_path)) if calls_path.exists() else 0)
        return fake_model_for(call, encounter)

    one_at_a_time = CallLimits(concurrency=1, rpm=50, call_timeout_s=5.0, max_attempts=1)
    result = await run(
        tmp_path, [ARMS["luna-low"]], cases("broker-full-measure"), repeats=4,
        limits=one_at_a_time, fakes=counting,
    )
    assert lines_seen == [0, 1, 2, 3]
    assert read_calls(calls_path) == list(result.records)


# --- how a call ended -----------------------------------------------------------------------------


async def test_each_way_a_call_can_end_is_classified(tmp_path: Path) -> None:
    faults: dict[int, Fault | type[FakeArbiterChatModel]] = {
        2: "refusal", 3: "unparseable", 4: "truncated", 5: "invented_id", 6: Unreachable,
    }
    result = await run(
        tmp_path, [ARMS["luna-low"]], cases("dune-pair-answers"), repeats=6, fakes=faulty(faults)
    )
    by_repeat = {record.repeat: record for record in result.records}
    assert {repeat: record.status for repeat, record in by_repeat.items()} == {
        1: "ok", 2: "refusal", 3: "invalid", 4: "truncated", 5: "rejected", 6: "error",
    }
    ok, refusal, _, truncated, rejected, error = (by_repeat[n] for n in range(1, 7))
    assert ok.picks is not None and ok.episode is not None and ok.raw_episode is not None
    assert all(by_repeat[n].picks is None and by_repeat[n].episode is None for n in range(2, 7))
    assert refusal.stop_reason == "refusal"
    assert truncated.stop_reason == "max_output_tokens"
    assert rejected.raw_episode is not None
    assert all(by_repeat[n].tokens is not None for n in range(1, 6))
    assert all(by_repeat[n].latency is not None for n in range(1, 6))
    # A transport error is retried until the attempts run out, then recorded with its message.
    assert error.attempts == FAST.max_attempts
    assert error.error is not None and "ConnectionError" in error.error
    assert error.tokens is None and error.cost_usd is None
    assert all(by_repeat[n].attempts == 1 for n in range(1, 6))


async def test_a_grave_pick_the_consequence_rules_drop_is_ok_and_recorded_as_none(
    tmp_path: Path,
) -> None:
    result = await run(
        tmp_path, [ARMS["luna-low"]], cases("dune-pair-answers"), repeats=3,
        fakes=faulty({1: "uncaused_grave", 2: "uncaused_grave", 3: "uncaused_grave"}),
    )
    assert len(result.records) == 3
    for record in result.records:
        assert record.status == "ok"
        assert [c.kind for c in record.corrections] == ["grave_without_cause"]
        assert record.episode != record.raw_episode
        # The record keeps the picks as the server kept them: the dropped grave is none.
        assert record.picks is not None
        assert record.picks[0] == TurnPick(entry=None, kind=PickKind.none)


@pytest.mark.usefixtures("priced_fake")
async def test_a_failed_calls_tokens_and_cost_are_recorded_and_spent_against_the_cap(
    tmp_path: Path,
) -> None:
    guard = SpendGuard(cap_usd=100.0)
    faults: dict[int, Fault | type[FakeArbiterChatModel]] = {
        1: "refusal", 2: "unparseable", 3: "truncated", 4: "invented_id",
    }
    result = await run(
        tmp_path, [ARMS["luna-low"]], cases("dune-pair-answers"), repeats=4,
        guard=guard, fakes=faulty(faults),
    )
    assert {record.status for record in result.records} == {
        "refusal", "invalid", "truncated", "rejected",
    }
    costs = [record.cost_usd for record in result.records]
    assert all(cost is not None and cost > 0 for cost in costs)
    assert all(record.tokens is not None and record.tokens.output > 0 for record in result.records)
    assert guard.spent_usd == pytest.approx(math.fsum(cost or 0.0 for cost in costs))
    assert guard.unknown_usd == 0.0
    assert guard.reserved_usd == 0.0


@pytest.mark.usefixtures("priced_fake")
@pytest.mark.parametrize("failing", [Unreachable, Hanging], ids=["transport-error", "timeout"])
async def test_an_attempt_that_never_reports_its_cost_keeps_its_worst_case(
    tmp_path: Path, failing: type[FakeArbiterChatModel]
) -> None:
    guard = SpendGuard(cap_usd=100.0)
    impatient = CallLimits(
        concurrency=4, rpm=50, call_timeout_s=0.05, max_attempts=3, retry_base_delay_s=0
    )
    selected = cases("broker-full-measure")
    result = await run(
        tmp_path, [ARMS["luna-low"]], selected, guard=guard, limits=impatient,
        fakes=faulty({1: failing}),
    )
    (record,) = result.records
    assert record.status == "error"
    assert record.attempts == 3
    worst = arbiter_worst_case(build_encounter(selected[0], fixture_content()))
    assert worst > 0
    assert guard.unknown_usd == pytest.approx(3 * worst)
    assert guard.spent_usd == 0.0


# --- the budget cap -------------------------------------------------------------------------------


@pytest.mark.usefixtures("priced_fake")
@pytest.mark.parametrize("concurrency", [1, 2, 12])
async def test_the_cap_stops_scheduling_new_calls_before_the_run_could_pass_it(
    tmp_path: Path, concurrency: int
) -> None:
    selected = cases("broker-full-measure", "dune-pair-answers")
    content = fixture_content()
    worst = max(arbiter_worst_case(build_encounter(case, content)) for case in selected)
    cap = 2.5 * worst
    guard = WatchedGuard(cap_usd=cap)
    limits = CallLimits(concurrency=concurrency, rpm=50, call_timeout_s=5.0, max_attempts=1)

    result = await run(
        tmp_path, [ARMS["luna-low"], ARMS["luna-high"]], selected, guard=guard, repeats=6,
        limits=limits,
    )

    made = result.records
    assert made and result.not_run
    # The fixture crosses the cap: had every planned call been made, the run would have passed it.
    mean_cost = math.fsum(record.cost_usd or 0.0 for record in made) / len(made)
    assert mean_cost * result.planned > cap
    # Spent plus every worst case in flight never passed the cap, so the spend cannot have.
    assert guard.peak_usd <= cap
    assert guard.spent_usd <= cap
    assert guard.stopped
    # Calls not made are returned, not recorded, so scoring's denominators stay true.
    assert len(made) + len(result.not_run) == result.planned
    assert len(read_calls(tmp_path / "run" / "calls.jsonl")) == len(made)
    planned = {(r.arm, r.case, r.repeat) for r in (*made, *result.not_run)}
    assert len(planned) == result.planned
    assert result.stopped_before == len(made) + 1


# --- a paid run -----------------------------------------------------------------------------------


@pytest.mark.parametrize("arm", list(ARMS.values()), ids=list(ARMS))
async def test_a_paid_run_refuses_an_unpriced_model_before_any_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, arm: Arm
) -> None:
    # Every arm in the live registry resolves to a model through the engine's own lookup.
    assert arm.model == model_id(arm.tier)
    monkeypatch.delitem(COST_PER_MILLION, arm.model, raising=False)
    # One unpriced arm among priced ones refuses the whole run.
    arms = list(dict.fromkeys([ARMS["luna-low"], arm]))
    with pytest.raises(UnpricedModelError) as caught:
        await run(tmp_path, arms, cases("broker-full-measure"), dry_run=False)
    assert arm.model in str(caught.value)
    assert "COST_PER_MILLION" in str(caught.value)
    assert not (tmp_path / "run" / "calls.jsonl").exists()


async def test_a_paid_run_without_its_providers_key_fails_before_any_call(tmp_path: Path) -> None:
    with pytest.raises(MissingApiKeyError, match="OPENAI_API_KEY"):
        await run(tmp_path, [ARMS["luna-low"]], cases("broker-full-measure"), dry_run=False)
    assert not (tmp_path / "run" / "calls.jsonl").exists()
