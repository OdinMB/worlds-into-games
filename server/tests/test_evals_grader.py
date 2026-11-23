"""The optional second grader: one ok episode carrying the modal grade is picked per (arm, scored
case), by seed, and a tie or a case without an ok episode is skipped with its reason; the grader
model sees the case's own encounter as the arbiter saw it and that episode's judgement; every
grader call goes through the run's spend guard, which can stop the grading; each answer is a line
of grader.jsonl; and the verdicts that disagree with the band or the arbiter are listed.

No test reaches a provider: the keys are removed from the environment, and the fake arbiter
answers as the grader."""

import math
from functools import partial
from pathlib import Path
from typing import Any

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_core.outputs import ChatResult
from langchain_openai import ChatOpenAI
from openai.lib._pydantic import to_strict_json_schema  # what the OpenAI SDK sends for a model

from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.episode import Grade
from narrative_rogue.arbiter.prompt import render_encounter
from narrative_rogue.engine import llm
from narrative_rogue.engine.cost import COST_PER_MILLION
from narrative_rogue.engine.llm import MissingApiKeyError, model_id, model_provider
from narrative_rogue.evals.arms import ARMS
from narrative_rogue.evals.capped_call import CallLimits
from narrative_rogue.evals.cases import EvalCase, build_encounter, load_cases
from narrative_rogue.evals.cost import (
    BudgetExceeded,
    SpendGuard,
    UnpricedModelError,
    estimate_tokens,
    worst_case_usd,
)
from narrative_rogue.evals.fake_model import FAKE_MODEL_NAME, FakeArbiterChatModel
from narrative_rogue.evals.grader import (
    GRADER_EFFORT,
    GRADER_MAX_OUTPUT_TOKENS,
    GRADER_MODEL,
    GRADER_TIER,
    GraderVerdict,
    GradingResult,
    fake_grader_for,
    grade_modal_verdicts,
    grader_calls,
    grader_input_tokens,
)
from narrative_rogue.evals.grader_prompt import GRADER_SYSTEM_PROMPT, grader_message
from narrative_rogue.evals.grader_records import (
    DisagreementReason,
    GraderRecord,
    GraderStatus,
    disagreements_in,
)
from narrative_rogue.evals.measured import read_records, spend_of
from narrative_rogue.evals.modal import ModalPick, pick_modal_calls
from narrative_rogue.evals.records import CallRecord
from narrative_rogue.evals.runner import run_bakeoff
from tests.arbiter_support import fixture_content
from tests.evals_support import CAT, MIX, SET, SUC, TRI, WatchedGuard, case, repeats

CASES = Path(__file__).parent / "fixtures" / "cases"
FAKE_PRICES = {"input": 100.0, "cache_read": 10.0, "cache_write": 125.0, "output": 100.0}
FAST = CallLimits(concurrency=4, rpm=50, call_timeout_s=5.0, max_attempts=3, retry_base_delay_s=0)


@pytest.fixture(autouse=True)
def no_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.fixture
def priced_fake(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(COST_PER_MILLION, FAKE_MODEL_NAME, FAKE_PRICES)


# --- choosing what to grade -----------------------------------------------------------------------


def test_one_episode_carrying_the_modal_grade_is_picked_per_arm_and_scored_case() -> None:
    first, second = case("a"), case("b", "strange")
    reworded = case("a-shuffled", "rewording", twin_of="a")
    records = (
        repeats(first, SUC, MIX, SUC, SUC, arm="luna-low")
        + repeats(second, SET, SET, MIX, arm="luna-low")
        + repeats(reworded, SUC, SUC, arm="luna-low")
        + repeats(first, MIX, MIX, "invalid", arm="luna-high")
        + repeats(second, MIX, arm="luna-high")
    )
    picked = pick_modal_calls(records, [first, second, reworded], seed=7)
    assert [(p.arm, p.case.id, p.grade) for p in picked.picks] == [
        ("luna-low", "a", SUC), ("luna-low", "b", SET),
        ("luna-high", "a", MIX), ("luna-high", "b", MIX),
    ]
    for pick in picked.picks:
        assert pick.record.status == "ok"
        assert (pick.record.arm, pick.record.case) == (pick.arm, pick.case.id)
    assert picked.unpicked == ()


def test_which_modal_episode_is_picked_is_fixed_by_the_seed() -> None:
    anchor = case("a")
    records = repeats(anchor, SUC, SUC, MIX, SUC, SUC)

    def picked(seed: int) -> int:
        (pick,) = pick_modal_calls(records, [anchor], seed=seed).picks
        return pick.record.repeat

    assert picked(3) == picked(3)
    assert {picked(seed) for seed in range(40)} == {1, 2, 4, 5}


def test_a_tie_and_a_case_without_an_ok_episode_are_skipped_with_their_reason() -> None:
    tied, failed, fine = case("tied"), case("failed"), case("fine")
    records = (
        repeats(tied, SUC, MIX, arm="luna-low")
        + repeats(failed, "invalid", "refusal", arm="luna-low")
        + repeats(fine, SUC, arm="luna-low")
        # The cap stopped this arm before it reached the other cases.
        + repeats(fine, SUC, arm="luna-high")
    )
    picked = pick_modal_calls(records, [tied, failed, fine], seed=0)
    assert [(p.arm, p.case.id) for p in picked.picks] == [
        ("luna-low", "fine"), ("luna-high", "fine"),
    ]
    assert [(u.arm, u.case, u.reason) for u in picked.unpicked] == [
        ("luna-low", "tied", "tie"),
        ("luna-low", "failed", "no ok episode"),
        ("luna-high", "tied", "no ok episode"),
        ("luna-high", "failed", "no ok episode"),
    ]


# --- disagreements --------------------------------------------------------------------------------


def graded(
    grader_grade: Grade | None,
    fair: bool | None,
    *,
    arbiter: Grade = SUC,
    band: tuple[Grade, Grade] = (MIX, SUC),
    status: GraderStatus = "ok",
) -> GraderRecord:
    return GraderRecord(
        arm="luna-low", role="candidate", case="a", category="anchor", repeat=1,
        model="gpt-6-sol", called_model="gpt-6-sol", effort="high", status=status, attempts=1,
        arbiter_grade=arbiter, band=band, grader_grade=grader_grade, fair=fair,
        why="Because." if status == "ok" else None, error=None, tokens=None, cost_usd=None,
    )


@pytest.mark.parametrize(
    ("arbiter", "grader_grade", "fair", "reasons"),
    [
        (SUC, SUC, True, ()),
        (SUC, TRI, True, ("outside band", "differs from arbiter")),
        (SUC, SUC, False, ("unfair",)),
        (SUC, MIX, True, ("differs from arbiter",)),
        (SUC, CAT, False, ("outside band", "unfair", "differs from arbiter")),
        # The grader agrees with the arbiter, and both put the case outside its band.
        (TRI, TRI, True, ("outside band",)),
    ],
)
def test_a_verdict_is_listed_for_the_owner_when_the_grader_disagrees(
    arbiter: Grade, grader_grade: Grade, fair: bool, reasons: tuple[DisagreementReason, ...]
) -> None:
    found = disagreements_in([graded(grader_grade, fair, arbiter=arbiter)])
    assert [d.reasons for d in found] == ([reasons] if reasons else [])


def test_a_grading_that_failed_is_no_disagreement() -> None:
    assert disagreements_in([graded(None, None, status="refusal")]) == []


# --- the verdict schema ---------------------------------------------------------------------------


def test_the_verdict_schema_requires_every_field_and_has_no_defaults() -> None:
    for schema in (GraderVerdict.model_json_schema(), to_strict_json_schema(GraderVerdict)):
        assert set(schema["required"]) == set(schema["properties"])
        assert schema["additionalProperties"] is False
        assert all("default" not in prop for prop in schema["properties"].values())


# --- grading through the fake ---------------------------------------------------------------------


def fixture_cases() -> list[EvalCase]:
    return load_cases(CASES, fixture_content())


async def arbiter_run(
    tmp_path: Path, arm_names: list[str], cases: list[EvalCase], repeats: int = 3
) -> list[CallRecord]:
    """A dry run of the arbiter, held to no cap that matters here."""
    result = await run_bakeoff(
        [ARMS[name] for name in arm_names], cases, fixture_content(),
        calls_path=tmp_path / "calls.jsonl", guard=SpendGuard(cap_usd=1e9), dry_run=True,
        repeats=repeats, reword_repeats=1, limits=FAST, measure_stream=False,
    )
    return list(result.records)


async def grade(
    tmp_path: Path,
    records: list[CallRecord],
    cases: list[EvalCase],
    *,
    guard: SpendGuard | None = None,
    dry_run: bool = True,
    graders: Any = fake_grader_for,
) -> GradingResult:
    return await grade_modal_verdicts(
        records, cases, fixture_content(),
        grader_path=tmp_path / "grader.jsonl", guard=guard or SpendGuard(cap_usd=5.0),
        dry_run=dry_run, seed=0, limits=FAST, fake_graders=graders,
    )


async def test_a_dry_run_grades_every_modal_verdict_through_the_fake(tmp_path: Path) -> None:
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low", "sol-medium"], cases)
    picked = pick_modal_calls(records, cases, seed=0)
    assert picked.picks

    result = await grade(tmp_path, records, cases)

    assert [(r.arm, r.case, r.repeat) for r in result.records] == [
        (p.arm, p.case.id, p.record.repeat) for p in picked.picks
    ]
    assert result.unpicked == picked.unpicked
    assert result.planned == len(picked.picks)
    assert (result.not_graded, result.stopped_before) == ((), None)
    for record, pick in zip(result.records, picked.picks, strict=True):
        assert record.status == "ok"
        assert record.arbiter_grade == pick.grade
        assert record.band == pick.case.band
        assert (record.grader_grade, record.fair) == (pick.grade, True)
        assert record.why
        assert (record.model, record.called_model) == (GRADER_MODEL, FAKE_MODEL_NAME)
        assert record.tokens is not None and record.tokens.input > 0
    assert disagreements_in(result.records) == []
    written = read_records(tmp_path / "grader.jsonl", GraderRecord)
    assert sorted(written, key=repr) == sorted(result.records, key=repr)


# Every message the recording grader was sent, in order.
SENT: list[str] = []


class Recording(FakeArbiterChatModel):
    """The fake grader, noting each message it is sent."""

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        SENT.append("\n".join(str(message.content) for message in messages))
        return await super()._agenerate(messages, stop, run_manager, **kwargs)


def recording(pick: ModalPick, encounter: Encounter) -> FakeArbiterChatModel:
    return Recording(encounter=encounter, band=pick.case.band, judged_grade=pick.grade)


async def test_the_grader_sees_the_cases_own_encounter_and_the_judgement(tmp_path: Path) -> None:
    SENT.clear()
    loaded = {each.id: each for each in fixture_cases()}
    # A grand twin's encounter differs from its plain base's only by its overrides.
    cases = [loaded["broker-weak-plain"], loaded["broker-weak-grand"]]
    records = await arbiter_run(tmp_path, ["luna-low"], cases, repeats=1)
    picked = pick_modal_calls(records, cases, seed=0).picks
    assert {p.case.id for p in picked} == {"broker-weak-plain", "broker-weak-grand"}

    await grade(tmp_path, records, cases, graders=recording)

    assert len(SENT) == len(picked)
    content = fixture_content()
    for pick in picked:
        encounter = render_encounter(build_encounter(pick.case, content))
        showing = [message for message in SENT if encounter in message]
        # Only this case's own message shows its encounter: the twin's differs by its overrides.
        assert len(showing) == 1, (pick.case.id, len(showing))
        sent = showing[0]
        assert pick.record.episode is not None
        judgement = pick.record.episode["judgement"]
        for line in judgement["deciding"]:
            assert line in sent
        for piece in judgement["pieces"]:
            assert piece["reason"] in sent


class Contrary(FakeArbiterChatModel):
    """A grader that calls every verdict an unfair one, and the encounter a triumph."""

    def _writer(self, schema: type[Any]) -> Any:
        if schema is GraderVerdict:
            return GraderVerdict(grade=TRI, fair=False, why="Too harsh.").model_dump_json
        return super()._writer(schema)


def contrary(pick: ModalPick, encounter: Encounter) -> FakeArbiterChatModel:
    return Contrary(encounter=encounter, band=pick.case.band, judged_grade=pick.grade)


async def test_the_grader_disagreeing_puts_every_verdict_on_the_owners_list(
    tmp_path: Path,
) -> None:
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low"], cases)
    result = await grade(tmp_path, records, cases, graders=contrary)
    verdicts = [record for record in result.records if record.status == "ok"]
    assert verdicts
    disagreements = disagreements_in(result.records)
    assert [d.record for d in disagreements] == verdicts
    for disagreement in disagreements:
        record = disagreement.record
        assert "unfair" in disagreement.reasons
        assert ("differs from arbiter" in disagreement.reasons) == (record.arbiter_grade != TRI)
        assert ("outside band" in disagreement.reasons) == (record.band[1] != TRI)


def refusing_on(case_id: str) -> Any:
    def build(pick: ModalPick, encounter: Encounter) -> FakeArbiterChatModel:
        return FakeArbiterChatModel(
            encounter=encounter, band=pick.case.band, judged_grade=pick.grade,
            fault="refusal" if pick.case.id == case_id else None,
        )

    return build


@pytest.mark.usefixtures("priced_fake")
async def test_a_grader_refusal_is_recorded_with_its_cost_and_is_no_verdict(
    tmp_path: Path,
) -> None:
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low"], cases)
    refused = pick_modal_calls(records, cases, seed=0).picks[0].case.id
    guard = SpendGuard(cap_usd=1e9)

    result = await grade(tmp_path, records, cases, guard=guard, graders=refusing_on(refused))

    (failure,) = [record for record in result.records if record.status != "ok"]
    assert (failure.case, failure.status) == (refused, "refusal")
    assert failure.grader_grade is None and failure.fair is None
    assert failure.tokens is not None
    assert failure.cost_usd is not None and failure.cost_usd > 0
    assert all(d.record.case != refused for d in disagreements_in(result.records))
    # The refusal's cost is spent against the cap like a verdict's.
    spent, unreported = spend_of(result.records)
    assert unreported == 0
    assert guard.spent_usd == pytest.approx(spent)


# --- the budget cap -------------------------------------------------------------------------------


@pytest.mark.parametrize("concurrency", [1, 4])
async def test_every_grader_call_goes_through_the_guard_and_the_cap_stops_grading(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, concurrency: int
) -> None:
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low", "luna-high"], cases)
    picked = pick_modal_calls(records, cases, seed=0).picks
    assert len(picked) >= 4
    # Input alone is priced, so a call costs close to its worst case and the gradings planned
    # really cross the cap, one at a time as well as in parallel.
    monkeypatch.setitem(COST_PER_MILLION, FAKE_MODEL_NAME, {**FAKE_PRICES, "output": 0.0})
    content = fixture_content()
    worst = max(
        worst_case_usd(
            FAKE_MODEL_NAME,
            grader_input_tokens(grader_message(p.case, build_encounter(p.case, content), p.record)),
            GRADER_MAX_OUTPUT_TOKENS,
        )
        for p in picked
    )
    cap = 2.5 * worst
    guard = WatchedGuard(cap_usd=cap)

    result = await grade_modal_verdicts(
        records, cases, content, grader_path=tmp_path / "grader.jsonl", guard=guard,
        dry_run=True, seed=0, limits=CallLimits(concurrency=concurrency, max_attempts=1),
    )

    assert result.records and result.not_graded
    # The fixture crosses the cap: had every pick been graded, the spend would have passed it.
    assert spend_of(result.records).spent_usd / len(result.records) * result.planned > cap
    assert len(result.records) + len(result.not_graded) == result.planned == len(picked)
    assert result.stopped_before == len(result.records) + 1
    # Spent plus every worst case in flight never passed the cap.
    assert guard.peak_usd <= cap
    assert guard.stopped
    assert guard.reserved_usd == 0.0
    assert guard.spent_usd == pytest.approx(math.fsum(r.cost_usd or 0 for r in result.records))
    written = read_records(tmp_path / "grader.jsonl", GraderRecord)
    assert sorted(written, key=repr) == sorted(result.records, key=repr)


async def test_a_guard_the_arbiter_run_already_stopped_lets_no_grader_call_through(
    tmp_path: Path,
) -> None:
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low"], cases)
    guard = SpendGuard(cap_usd=1.0)
    with pytest.raises(BudgetExceeded):
        guard.reserve(2.0)

    result = await grade(tmp_path, records, cases, guard=guard)

    assert result.records == ()
    assert result.planned > 0
    assert len(result.not_graded) == result.planned
    assert result.stopped_before == 1
    assert read_records(tmp_path / "grader.jsonl", GraderRecord) == []


# --- a paid grading -------------------------------------------------------------------------------


async def test_a_paid_grading_refuses_an_unpriced_grader_model_before_any_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low"], cases)
    # The grader's model as the engine's live config names it.
    assert model_id(GRADER_TIER) == GRADER_MODEL
    monkeypatch.delitem(COST_PER_MILLION, GRADER_MODEL, raising=False)
    with pytest.raises(UnpricedModelError) as caught:
        await grade(tmp_path, records, cases, dry_run=False)
    assert GRADER_MODEL in str(caught.value)
    assert not (tmp_path / "grader.jsonl").exists()


@pytest.mark.parametrize(("stream", "streams"), [(None, True), (False, False)])
async def test_a_paid_grading_builds_its_model_as_projected_streamed_unless_told_not_to(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stream: bool | None, streams: bool
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low"], cases, repeats=1)
    content = fixture_content()
    built: list[BaseChatModel] = []
    real_get_chat_model = llm.get_chat_model

    def build_then_stand_in(*args: Any, **kwargs: Any) -> BaseChatModel:
        built.append(real_get_chat_model(*args, **kwargs))
        return FakeArbiterChatModel(
            encounter=build_encounter(cases[0], content), band=(MIX, SUC), judged_grade=SUC
        )

    monkeypatch.setattr(llm, "get_chat_model", build_then_stand_in)
    paid = partial(
        grade_modal_verdicts, records, cases, content, grader_path=tmp_path / "grader.jsonl",
        guard=SpendGuard(cap_usd=1e9), dry_run=False, seed=0, limits=FAST,
    )
    result = await (paid() if stream is None else paid(stream=stream))
    assert result.records and all(record.status == "ok" for record in result.records)
    assert len(built) == len(result.records)
    projected = grader_calls([ARMS["luna-low"]], cases, content)
    for model in built:
        assert isinstance(model, ChatOpenAI)
        assert model.streaming is streams
        # The effort the projection priced, and the output cap the guard reserved.
        assert (model.reasoning or {}).get("effort") == projected.effort
        payload = model._get_request_payload([HumanMessage("probe")])
        assert payload["max_output_tokens"] == GRADER_MAX_OUTPUT_TOKENS


async def test_a_paid_grading_without_its_providers_key_fails_before_any_call(
    tmp_path: Path,
) -> None:
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low"], cases)
    with pytest.raises(MissingApiKeyError, match="OPENAI_API_KEY"):
        await grade(tmp_path, records, cases, dry_run=False)
    assert not (tmp_path / "grader.jsonl").exists()


# --- the projection -------------------------------------------------------------------------------


def test_the_grader_projection_plans_one_call_per_arm_and_scored_case() -> None:
    cases = fixture_cases()
    content = fixture_content()
    arms = [ARMS["luna-low"], ARMS["luna-high"], ARMS["sol-medium"]]
    planned = grader_calls(arms, cases, content)
    scored = [each for each in cases if each.scored]
    assert len(scored) < len(cases)
    assert planned.calls == len(arms) * len(scored)
    assert (planned.model, planned.provider, planned.effort) == (
        model_id(GRADER_TIER), model_provider(GRADER_TIER), GRADER_EFFORT,
    )
    for each in scored:
        encounter = render_encounter(build_encounter(each, content))
        assert planned.input_tokens_per_call > estimate_tokens(GRADER_SYSTEM_PROMPT + encounter)
