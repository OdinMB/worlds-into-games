"""The keyless stand-in arbiter: for a band and a seed it writes a legal episode for the encounter,
the same one for the same seed, inside the band; its raw reply has the shape the real
integrations give `generate_structured`, usage included; and each fault produces its raw shape."""

from typing import Any

import pytest
from langchain_core.exceptions import ModelRefusalError
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel

from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.enforce import EpisodeRejected, enforce
from narrative_rogue.arbiter.episode import Episode, Grade
from narrative_rogue.evals.cost import estimate_tokens
from narrative_rogue.evals.fake_model import FAKE_MODEL_NAME, FakeArbiterChatModel, Fault
from narrative_rogue.evals.grader_schema import GraderVerdict
from tests.arbiter_support import assemble, broker_setup, dune_encounter

ENCOUNTERS = {
    "dune-pair": dune_encounter(),
    "dune-lone": dune_encounter("tariq"),
    "dune-trio": dune_encounter("hasna", "idris", "tariq"),
    "broker": assemble(broker_setup()),
}
BANDS = [
    (Grade.catastrophe, Grade.catastrophe),
    (Grade.catastrophe, Grade.setback),
    (Grade.setback, Grade.mixed),
    (Grade.mixed, Grade.success),
    (Grade.success, Grade.triumph),
    (Grade.catastrophe, Grade.triumph),
]
SEEDS = range(8)

SYSTEM = "You are the arbiter."
USER = "<encounter>the encounter</encounter>"


async def reply(model: FakeArbiterChatModel, schema: type[BaseModel] = Episode) -> dict[str, Any]:
    runnable = model.with_structured_output(schema, include_raw=True, method="json_schema")
    result = await runnable.ainvoke([SystemMessage(SYSTEM), HumanMessage(USER)])
    assert isinstance(result, dict)
    return result


def fake(
    encounter: Encounter,
    band: tuple[Grade, Grade] = (Grade.mixed, Grade.success),
    seed: int | str = 0,
    fault: Fault | None = None,
) -> FakeArbiterChatModel:
    return FakeArbiterChatModel(encounter=encounter, band=band, seed=seed, fault=fault)


# --- the episode it writes ------------------------------------------------------------------------


@pytest.mark.parametrize("name", list(ENCOUNTERS))
@pytest.mark.parametrize("band", BANDS, ids=lambda band: f"{band[0]}-{band[1]}")
async def test_its_episode_is_legal_for_the_encounter_and_graded_inside_the_band(
    name: str, band: tuple[Grade, Grade]
) -> None:
    encounter = ENCOUNTERS[name]
    low, high = band
    for seed in SEEDS:
        parsed = (await reply(fake(encounter, band, seed)))["parsed"]
        assert isinstance(parsed, Episode)
        result = enforce(parsed, encounter)
        assert result.corrections == (), (seed, result.corrections)
        assert low.ordinal <= result.episode.judgement.grade.ordinal <= high.ordinal


async def test_the_whole_band_is_reached_across_seeds() -> None:
    grades = {
        (await reply(fake(ENCOUNTERS["dune-pair"], (Grade.catastrophe, Grade.triumph), seed)))[
            "parsed"
        ].judgement.grade
        for seed in range(40)
    }
    assert grades == set(Grade)


async def test_the_same_seed_writes_the_same_episode_and_other_seeds_differ() -> None:
    encounter = ENCOUNTERS["dune-pair"]
    first = (await reply(fake(encounter, seed="arm/case/1")))["raw"].content
    again = (await reply(fake(encounter, seed="arm/case/1")))["raw"].content
    others = {(await reply(fake(encounter, seed=f"arm/case/{n}")))["raw"].content for n in range(5)}
    assert first == again
    assert len(others) > 1


def test_a_band_upside_down_is_refused() -> None:
    with pytest.raises(ValueError, match="band"):
        fake(ENCOUNTERS["broker"], (Grade.success, Grade.setback))


# --- the raw reply --------------------------------------------------------------------------------


async def test_its_raw_reply_carries_the_json_and_usage_like_a_real_model() -> None:
    result = await reply(fake(ENCOUNTERS["broker"]))
    raw = result["raw"]
    assert isinstance(raw, AIMessage)
    assert isinstance(raw.content, str)
    assert result["parsing_error"] is None
    assert Episode.model_validate_json(raw.content) == result["parsed"]
    assert raw.usage_metadata is not None
    assert raw.usage_metadata["input_tokens"] == estimate_tokens(SYSTEM + USER)
    assert raw.usage_metadata["output_tokens"] == estimate_tokens(raw.content)
    assert raw.response_metadata["normalized_finish_reason"] == "stop"
    assert raw.response_metadata["model_name"] == FAKE_MODEL_NAME


async def test_a_schema_it_cannot_write_is_refused() -> None:
    class Other(BaseModel):
        text: str

    with pytest.raises(ValueError, match="Other"):
        fake(ENCOUNTERS["broker"]).with_structured_output(Other, include_raw=True)


# --- as the grader --------------------------------------------------------------------------------


@pytest.mark.parametrize("judged", list(Grade))
async def test_as_the_grader_it_returns_the_judged_grade_marked_fair(judged: Grade) -> None:
    model = FakeArbiterChatModel(
        encounter=ENCOUNTERS["broker"], band=(Grade.mixed, Grade.success), judged_grade=judged
    )
    result = await reply(model, GraderVerdict)
    verdict = result["parsed"]
    assert isinstance(verdict, GraderVerdict)
    assert (verdict.grade, verdict.fair) == (judged, True)
    raw = result["raw"]
    assert raw.usage_metadata["input_tokens"] == estimate_tokens(SYSTEM + USER)
    assert raw.response_metadata["model_name"] == FAKE_MODEL_NAME


def test_without_the_judged_grade_it_cannot_answer_as_the_grader() -> None:
    with pytest.raises(ValueError, match="GraderVerdict"):
        fake(ENCOUNTERS["broker"]).with_structured_output(GraderVerdict, include_raw=True)


# --- faults ---------------------------------------------------------------------------------------


async def test_a_refusal_comes_back_as_the_integrations_report_it() -> None:
    result = await reply(fake(ENCOUNTERS["broker"], fault="refusal"))
    assert result["parsed"] is None
    assert isinstance(result["parsing_error"], ModelRefusalError)
    assert result["raw"].response_metadata["normalized_finish_reason"] == "refusal"
    assert result["raw"].usage_metadata["output_tokens"] > 0


@pytest.mark.parametrize(
    ("fault", "normalized", "incomplete"),
    [("unparseable", "stop", None), ("truncated", "length", "max_output_tokens")],
)
async def test_an_unreadable_reply_has_no_parse_and_its_stop_reason(
    fault: Fault, normalized: str, incomplete: str | None
) -> None:
    result = await reply(fake(ENCOUNTERS["broker"], fault=fault))
    assert result["parsed"] is None
    assert result["parsing_error"] is not None
    metadata = result["raw"].response_metadata
    assert metadata["normalized_finish_reason"] == normalized
    assert (metadata.get("incomplete_details") or {}).get("reason") == incomplete


async def test_an_invented_id_fault_parses_but_cannot_be_repaired() -> None:
    encounter = ENCOUNTERS["dune-pair"]
    parsed = (await reply(fake(encounter, fault="invented_id")))["parsed"]
    assert isinstance(parsed, Episode)
    with pytest.raises(EpisodeRejected):
        enforce(parsed, encounter)


@pytest.mark.parametrize("name", list(ENCOUNTERS))
async def test_an_over_budget_fault_is_clamped_by_the_harm_rules(name: str) -> None:
    encounter = ENCOUNTERS[name]
    for seed in SEEDS:
        parsed = (await reply(fake(encounter, seed=seed, fault="over_budget")))["parsed"]
        kinds = {correction.kind for correction in enforce(parsed, encounter).corrections}
        assert "harm_over_budget" in kinds
        assert not kinds & {"invented_reference", "invented_liability", "invalid_consequence"}
