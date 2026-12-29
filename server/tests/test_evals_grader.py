"""The optional second grader: it grades the modal episodes `evals.modal` chooses, one per (arm,
scored case), and reports the (arm, case)s left unchosen; the grader model sees the case's own
encounter as the arbiter saw it and that episode's judgement; a verdict without one kind per turn
is recorded as invalid; every grader call goes through the run's spend guard, which can stop the
grading; each answer is a line of grader.jsonl; and the verdicts that disagree with the
expectation or the arbiter, judged by kinds, are listed.

No test reaches a provider: the keys are removed from the environment, and the fake arbiter
answers as the grader."""

import math
from pathlib import Path
from typing import Any

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_core.outputs import ChatResult
from langchain_openai import ChatOpenAI
from openai.lib._pydantic import to_strict_json_schema  # what the OpenAI SDK sends for a model

from tests.arbiter_support import fixture_content
from tests.evals_support import BAD, GOOD, GRAVE, NONE, Kinds, WatchedGuard, every
from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.arbiter.prompt import render_encounter
from worlds_into_games.engine import llm
from worlds_into_games.engine.cost import COST_PER_MILLION
from worlds_into_games.engine.llm import MissingApiKeyError, model_id, model_provider
from worlds_into_games.evals import grader as grader_module
from worlds_into_games.evals.arms import ARMS
from worlds_into_games.evals.capped_call import CallLimits
from worlds_into_games.evals.cases import EvalCase, build_encounter, load_cases
from worlds_into_games.evals.cost import (
    BudgetExceeded,
    SpendGuard,
    UnpricedModelError,
    estimate_tokens,
    worst_case_usd,
)
from worlds_into_games.evals.fake_model import FAKE_MODEL_NAME, FakeArbiterChatModel
from worlds_into_games.evals.grader import (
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
from worlds_into_games.evals.grader_prompt import grader_message, grader_system_prompt
from worlds_into_games.evals.grader_records import (
    DisagreementReason,
    GraderRecord,
    GraderStatus,
    disagreements_in,
)
from worlds_into_games.evals.measured import read_records, spend_of
from worlds_into_games.evals.modal import ModalEpisode, modal_episodes
from worlds_into_games.evals.picks import KIND_ORDER, PickKind
from worlds_into_games.evals.records import CallRecord
from worlds_into_games.evals.runner import run_bakeoff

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


# --- disagreements --------------------------------------------------------------------------------

# The case's expectation as a record carries it: turn 1 names one gift by id, turn 2 accepts none or
# any good pick, turn 3 any good pick.
EXPECT = (("a-gift",), ("none", "good"), ("good",))
EXPECTED_KINDS = ((GOOD,), (NONE, GOOD), (GOOD,))


def graded(
    grader_kinds: tuple[PickKind, ...] | None,
    fair: bool | None,
    *,
    arbiter: Kinds = (GOOD, NONE, GOOD),
    status: GraderStatus = "ok",
) -> GraderRecord:
    return GraderRecord(
        arm="luna-low", role="candidate", case="a", category="anchor", repeat=1,
        model="gpt-6-sol", called_model="gpt-6-sol", effort="high", status=status, attempts=1,
        arbiter_kinds=arbiter, expect=EXPECT, expected_kinds=EXPECTED_KINDS,
        grader_kinds=grader_kinds, fair=fair, why="Because." if status == "ok" else None,
        error=None, tokens=None, cost_usd=None,
    )


@pytest.mark.parametrize(
    ("arbiter", "grader_kinds", "fair", "reasons"),
    [
        ((GOOD, NONE, GOOD), (GOOD, NONE, GOOD), True, ()),
        (
            (GOOD, NONE, GOOD), (GOOD, BAD, GOOD), True,
            ("outside expectation", "differs from arbiter"),
        ),
        ((GOOD, NONE, GOOD), (GOOD, NONE, GOOD), False, ("unfair",)),
        # Good is accepted on turn 2 as well as none.
        ((GOOD, NONE, GOOD), (GOOD, GOOD, GOOD), True, ("differs from arbiter",)),
        (
            (GOOD, NONE, GOOD), (GRAVE, NONE, BAD), False,
            ("outside expectation", "unfair", "differs from arbiter"),
        ),
        # The grader agrees with the arbiter, and both end a turn outside the expectation.
        ((BAD, NONE, GOOD), (BAD, NONE, GOOD), True, ("outside expectation",)),
    ],
)
def test_a_verdict_is_listed_for_the_owner_when_the_grader_disagrees(
    arbiter: Kinds, grader_kinds: Kinds, fair: bool, reasons: tuple[DisagreementReason, ...]
) -> None:
    found = disagreements_in([graded(grader_kinds, fair, arbiter=arbiter)])
    assert [d.reasons for d in found] == ([reasons] if reasons else [])


@pytest.mark.parametrize("status", ["refusal", "invalid"])
def test_a_grading_that_failed_is_no_disagreement(status: GraderStatus) -> None:
    # An invalid verdict may still carry kinds, too few to judge by.
    kinds = (GRAVE, GRAVE) if status == "invalid" else None
    assert disagreements_in([graded(kinds, False if kinds else None, status=status)]) == []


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


async def test_a_dry_run_grades_every_modal_episode_through_the_fake(tmp_path: Path) -> None:
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low", "sol-medium"], cases)
    chosen = modal_episodes(records, cases, seed=0)
    assert chosen.episodes

    result = await grade(tmp_path, records, cases)

    # Exactly the modal episodes are graded, in the order chosen.
    assert [(r.arm, r.case, r.repeat) for r in result.records] == [
        (e.arm, e.case.id, e.record.repeat) for e in chosen.episodes
    ]
    assert result.unchosen == chosen.unchosen
    assert result.planned == len(chosen.episodes)
    assert (result.not_graded, result.stopped_before) == ((), None)
    for record, episode in zip(result.records, chosen.episodes, strict=True):
        assert record.status == "ok"
        assert record.arbiter_kinds == episode.kinds
        assert record.expect == tuple(turn.tokens for turn in episode.case.expect)
        assert record.expected_kinds == tuple(
            tuple(kind for kind in KIND_ORDER if kind in turn.kinds)
            for turn in episode.case.expect
        )
        assert (record.grader_kinds, record.fair) == (episode.kinds, True)
        assert record.why
        assert (record.model, record.called_model) == (GRADER_MODEL, FAKE_MODEL_NAME)
        assert record.tokens is not None and record.tokens.input > 0
    # The fake arbiter's picks stay inside the fixture cases' expectations.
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


def recording(episode: ModalEpisode, encounter: Encounter) -> FakeArbiterChatModel:
    return Recording(encounter=encounter, expect=episode.case.expect, judged_kinds=episode.kinds)


async def test_the_grader_sees_the_cases_own_encounter_and_the_judgement(tmp_path: Path) -> None:
    SENT.clear()
    loaded = {each.id: each for each in fixture_cases()}
    # A grand twin's encounter differs from its plain base's only by its overrides.
    cases = [loaded["broker-weak-plain"], loaded["broker-weak-grand"]]
    records = await arbiter_run(tmp_path, ["luna-low"], cases, repeats=1)
    chosen = modal_episodes(records, cases, seed=0).episodes
    assert {e.case.id for e in chosen} == {"broker-weak-plain", "broker-weak-grand"}

    await grade(tmp_path, records, cases, graders=recording)

    assert len(SENT) == len(chosen)
    content = fixture_content()
    for episode in chosen:
        encounter = render_encounter(build_encounter(episode.case, content))
        showing = [message for message in SENT if encounter in message]
        # Only this case's own message shows its encounter: the twin's differs by its overrides.
        assert len(showing) == 1, (episode.case.id, len(showing))
        sent = showing[0]
        assert episode.record.episode is not None
        judgement = episode.record.episode["judgement"]
        for line in judgement["deciding"]:
            assert line in sent
        for piece in judgement["pieces"]:
            assert piece["reason"] in sent


def answering(kinds: tuple[PickKind, ...], *, fair: bool, why: str) -> type[FakeArbiterChatModel]:
    """A fake grader class whose every verdict gives `kinds` with `fair` and `why`."""

    class Answering(FakeArbiterChatModel):
        def _writer(self, schema: type[Any]) -> Any:
            if schema is GraderVerdict:
                return GraderVerdict(kinds=kinds, fair=fair, why=why).model_dump_json
            return super()._writer(schema)

    return Answering


def graders_of(model: type[FakeArbiterChatModel]) -> Any:
    def build(episode: ModalEpisode, encounter: Encounter) -> FakeArbiterChatModel:
        return model(encounter=encounter, expect=episode.case.expect, judged_kinds=episode.kinds)

    return build


async def test_the_grader_disagreeing_puts_every_verdict_on_the_owners_list(
    tmp_path: Path,
) -> None:
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low"], cases)
    contrary = answering(every(GRAVE), fair=False, why="Too kind.")
    result = await grade(tmp_path, records, cases, graders=graders_of(contrary))
    verdicts = [record for record in result.records if record.status == "ok"]
    assert verdicts
    disagreements = disagreements_in(result.records)
    assert [d.record for d in disagreements] == verdicts
    for disagreement in disagreements:
        record = disagreement.record
        assert "unfair" in disagreement.reasons
        differs = record.arbiter_kinds != every(GRAVE)
        assert ("differs from arbiter" in disagreement.reasons) == differs
        outside = any(GRAVE not in kinds for kinds in record.expected_kinds)
        assert ("outside expectation" in disagreement.reasons) == outside


@pytest.mark.parametrize(
    ("kinds", "status"),
    [((GOOD, GOOD), "invalid"), ((GOOD,) * 4, "invalid"), ((GOOD,) * 3, "ok")],
    ids=["two-kinds", "four-kinds", "three-kinds"],
)
async def test_a_verdict_without_one_kind_per_turn_is_recorded_as_invalid(
    tmp_path: Path, kinds: tuple[PickKind, ...], status: GraderStatus
) -> None:
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low"], cases)
    model = answering(kinds, fair=True, why="Counted.")
    result = await grade(tmp_path, records, cases, graders=graders_of(model))
    assert result.records
    for record in result.records:
        assert record.status == status
        # The wrong count is recorded as given, not lost to a failed parse.
        assert record.grader_kinds == kinds
        assert (record.error is not None) == (status == "invalid")
    if status == "invalid":
        assert disagreements_in(result.records) == []


def refusing_on(case_id: str) -> Any:
    def build(episode: ModalEpisode, encounter: Encounter) -> FakeArbiterChatModel:
        return FakeArbiterChatModel(
            encounter=encounter, expect=episode.case.expect, judged_kinds=episode.kinds,
            fault="refusal" if episode.case.id == case_id else None,
        )

    return build


@pytest.mark.usefixtures("priced_fake")
async def test_a_grader_refusal_is_recorded_with_its_cost_and_is_no_verdict(
    tmp_path: Path,
) -> None:
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low"], cases)
    refused = modal_episodes(records, cases, seed=0).episodes[0].case.id
    guard = SpendGuard(cap_usd=1e9)

    result = await grade(tmp_path, records, cases, guard=guard, graders=refusing_on(refused))

    (failure,) = [record for record in result.records if record.status != "ok"]
    assert (failure.case, failure.status) == (refused, "refusal")
    assert failure.grader_kinds is None and failure.fair is None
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
    chosen = modal_episodes(records, cases, seed=0).episodes
    assert len(chosen) >= 4
    # Input alone is priced, so a call costs close to its worst case and the gradings planned
    # really cross the cap, one at a time as well as in parallel.
    monkeypatch.setitem(COST_PER_MILLION, FAKE_MODEL_NAME, {**FAKE_PRICES, "output": 0.0})
    content = fixture_content()
    worst = max(
        worst_case_usd(
            FAKE_MODEL_NAME,
            grader_input_tokens(
                grader_message(e.case, build_encounter(e.case, content), e.record), content.setting
            ),
            GRADER_MAX_OUTPUT_TOKENS,
        )
        for e in chosen
    )
    cap = 2.5 * worst
    guard = WatchedGuard(cap_usd=cap)

    result = await grade_modal_verdicts(
        records, cases, content, grader_path=tmp_path / "grader.jsonl", guard=guard,
        dry_run=True, seed=0, limits=CallLimits(concurrency=concurrency, max_attempts=1),
    )

    assert result.records and result.not_graded
    # The fixture crosses the cap: had every episode been graded, the spend would have passed it.
    assert spend_of(result.records).spent_usd / len(result.records) * result.planned > cap
    assert len(result.records) + len(result.not_graded) == result.planned == len(chosen)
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


async def paid_grading_models(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **grading: Any
) -> list[ChatOpenAI]:
    """The grader models a paid grading of a one-repeat luna-low run builds, one per call, each
    built as a paid run builds it and then stood in for by the fake, so no call is made."""
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low"], cases, repeats=1)
    content = fixture_content()
    built: list[BaseChatModel] = []
    real_get_chat_model = llm.get_chat_model

    def build_then_stand_in(*args: Any, **kwargs: Any) -> BaseChatModel:
        built.append(real_get_chat_model(*args, **kwargs))
        return FakeArbiterChatModel(
            encounter=build_encounter(cases[0], content), expect=cases[0].expect,
            judged_kinds=every(GOOD),
        )

    monkeypatch.setattr(llm, "get_chat_model", build_then_stand_in)
    result = await grade_modal_verdicts(
        records, cases, content, grader_path=tmp_path / "grader.jsonl",
        guard=SpendGuard(cap_usd=1e9), dry_run=False, seed=0, limits=FAST, **grading,
    )
    assert result.records and all(record.status == "ok" for record in result.records)
    assert len(built) == len(result.records)
    assert all(isinstance(model, ChatOpenAI) for model in built)
    return [model for model in built if isinstance(model, ChatOpenAI)]


@pytest.mark.parametrize(("stream", "streams"), [(None, True), (False, False)])
async def test_a_paid_grading_builds_its_model_as_projected_streamed_unless_told_not_to(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stream: bool | None, streams: bool
) -> None:
    grading = {} if stream is None else {"stream": stream}
    built = await paid_grading_models(tmp_path, monkeypatch, **grading)
    projected = grader_calls([ARMS["luna-low"]], fixture_cases(), fixture_content())
    for model in built:
        assert model.streaming is streams
        # The effort the projection priced, and the output cap the guard reserved.
        assert (model.reasoning or {}).get("effort") == projected.effort
        payload = model._get_request_payload([HumanMessage("probe")])
        assert payload["max_output_tokens"] == GRADER_MAX_OUTPUT_TOKENS


async def test_a_paid_grading_model_makes_one_request_and_leaves_retrying_to_the_capped_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for model in await paid_grading_models(tmp_path, monkeypatch):
        # The OpenAI SDK client the integration calls through retries nothing itself, so each
        # attempt the budget cap reserves a worst case for is one billed request (ADR-0040).
        assert model.root_async_client is not None
        assert model.root_async_client.max_retries == 0


async def test_a_grader_model_given_to_the_grading_is_used_as_configured(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cases = fixture_cases()
    records = await arbiter_run(tmp_path, ["luna-low"], cases, repeats=1)
    asked: list[dict[str, Any]] = []
    real_generate_structured = grader_module.generate_structured

    async def recording(*args: Any, **kwargs: Any) -> Any:
        asked.append(kwargs)
        return await real_generate_structured(*args, **kwargs)

    monkeypatch.setattr(grader_module, "generate_structured", recording)
    result = await grade(tmp_path, records, cases)
    assert asked and len(asked) == len(result.records)
    for kwargs in asked:
        assert kwargs["chat_model"] is not None
        assert not {"max_tokens", "max_retries"} & kwargs.keys()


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
        prompt = grader_system_prompt(content.setting)
        assert planned.input_tokens_per_call > estimate_tokens(prompt + encounter)
