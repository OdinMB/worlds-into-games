"""The keyless stand-in arbiter: for an expectation and a seed it writes a legal episode for the
encounter, the same one for the same seed, each turn ending with a pick the expectation accepts
where one is legal and with none where none is; the facts follow the pick, so the server keeps
every pick and corrects nothing; its raw reply has the shape the real integrations give
`generate_structured`, usage included; and each fault produces its raw shape."""

from collections.abc import Sequence
from functools import cache
from pathlib import Path
from typing import Any

import pytest
from langchain_core.exceptions import ModelRefusalError
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel

from narrative_rogue.arbiter.consequences import applied_consequences
from narrative_rogue.arbiter.encounter import SPENT, Encounter
from narrative_rogue.arbiter.enforce import EpisodeRejected, enforce
from narrative_rogue.arbiter.episode import Episode, PieceEffect
from narrative_rogue.content.models import Severity
from narrative_rogue.evals.cases import EvalCase, Expectation, build_encounter, load_cases
from narrative_rogue.evals.cost import estimate_tokens
from narrative_rogue.evals.crossings import crossings_in
from narrative_rogue.evals.fake_model import FAKE_MODEL_NAME, FakeArbiterChatModel, Fault
from narrative_rogue.evals.grader_schema import GraderVerdict
from narrative_rogue.evals.picks import KIND_ORDER, PickKind, TurnExpectation, TurnPick
from tests.arbiter_support import assemble, broker_setup, dune_encounter, extra, fixture_content
from tests.evals_support import BAD, GOOD, GRAVE, NONE, Kinds, expecting, well_encounter

CASES = Path(__file__).parent / "fixtures" / "cases"


def asking() -> Encounter:
    """The dune pair with a good that needs the ask met and the price of the ask unmet at the end
    on its list."""
    encounter = dune_encounter()
    entries = (
        extra("dune-gift", "good", "camp-job-gained", ask="met"),
        extra("dune-dry-crossing", "bad", "camp-job-lost", ask="unmet-at-end"),
    )
    core = encounter.challenge.model_copy(
        update={"consequences": (*encounter.challenge.consequences, *entries)}
    )
    return encounter.model_copy(update={"challenge": core})


ENCOUNTERS = {
    "dune-pair": dune_encounter(),
    "dune-lone": dune_encounter("tariq"),
    "dune-trio": dune_encounter("hasna", "idris", "tariq"),
    "broker": assemble(broker_setup()),
    "dune-asking": asking(),
}
EVERY_KIND = list(KIND_ORDER)
# Expectations any encounter can meet only in part: every kind on every turn, and harm alone.
OPEN = expecting(EVERY_KIND, EVERY_KIND, EVERY_KIND)
HARSH = expecting(["grave", "bad"], ["grave", "bad"], ["grave", "bad"])
SEEDS = range(12)

SYSTEM = "You are the arbiter."
USER = "<encounter>the encounter</encounter>"


@cache
def fixture_cases() -> tuple[EvalCase, ...]:
    return tuple(load_cases(CASES, fixture_content()))


async def reply(model: FakeArbiterChatModel, schema: type[BaseModel] = Episode) -> dict[str, Any]:
    runnable = model.with_structured_output(schema, include_raw=True, method="json_schema")
    result = await runnable.ainvoke([SystemMessage(SYSTEM), HumanMessage(USER)])
    assert isinstance(result, dict)
    return result


def fake(
    encounter: Encounter,
    expect: Expectation = OPEN,
    seed: int | str = 0,
    fault: Fault | None = None,
) -> FakeArbiterChatModel:
    return FakeArbiterChatModel(encounter=encounter, expect=expect, seed=seed, fault=fault)


async def written(encounter: Encounter, expect: Expectation, seed: int | str) -> Episode:
    parsed = (await reply(fake(encounter, expect, seed)))["parsed"]
    assert isinstance(parsed, Episode)
    return parsed


def kept_picks(episode: Episode, encounter: Encounter) -> list[TurnPick]:
    """Each turn's pick as the server keeps it, `none` for a turn without one."""
    kept = {applied.turn: applied.entry for applied in applied_consequences(encounter, episode)}
    return [TurnPick.of(kept.get(turn)) for turn in (1, 2, 3)]


def by_ids(encounter: Encounter, *turns: Sequence[str]) -> Expectation:
    """The expectation the three turns' tokens write, ids read against the encounter's list."""
    severities: dict[str, Severity] = {e.id: e.severity for e in encounter.consequences}
    first, second, third = (TurnExpectation.of(tokens, severities) for tokens in turns)
    return first, second, third


# --- the picks it makes ---------------------------------------------------------------------------


@pytest.mark.parametrize("name", list(ENCOUNTERS))
@pytest.mark.parametrize("expect", [OPEN, HARSH], ids=["every-kind", "harm-only"])
async def test_on_any_encounter_its_episode_passes_enforce_without_a_correction(
    name: str, expect: Expectation
) -> None:
    encounter = ENCOUNTERS[name]
    seen: set[PickKind] = set()
    for seed in SEEDS:
        episode = await written(encounter, expect, seed)
        result = enforce(episode, encounter)
        assert result.corrections == (), (seed, result.corrections)
        assert result.episode == episode
        for pick, expectation in zip(kept_picks(episode, encounter), expect, strict=True):
            # A turn whose tokens have no legal entry left ends with none.
            assert expectation.accepts(pick) or pick.kind is NONE, (seed, pick)
            seen.add(pick.kind)
    # Picks were made, so the server had something to keep or drop.
    assert seen - {NONE}


@pytest.mark.parametrize("case_id", [case.id for case in fixture_cases()])
async def test_with_a_satisfiable_expectation_its_picks_stay_inside_it(case_id: str) -> None:
    (case,) = [case for case in fixture_cases() if case.id == case_id]
    encounter = build_encounter(case, fixture_content())
    for seed in SEEDS:
        episode = await written(encounter, case.expect, seed)
        assert enforce(episode, encounter).corrections == (), seed
        picks = kept_picks(episode, encounter)
        accepted = [e.accepts(pick) for pick, e in zip(picks, case.expect, strict=True)]
        assert all(accepted), (seed, picks)


async def test_every_kind_a_turn_accepts_is_reached_across_seeds() -> None:
    encounter = ENCOUNTERS["dune-pair"]
    first_turns = {
        kept_picks(await written(encounter, OPEN, seed), encounter)[0].kind for seed in range(40)
    }
    assert first_turns == set(PickKind)


async def test_a_turn_with_no_legal_token_left_ends_with_none() -> None:
    encounter = ENCOUNTERS["broker"]
    # A gift for the caravan can be picked once only, and nobody forward arrived Spent to rest.
    once = by_ids(encounter, *[["salt-pan-broker-knot-cut"]] * 3)
    never = by_ids(encounter, *[["salt-pan-broker-rest-on-the-mat"]] * 3)
    for seed in SEEDS:
        assert [p.entry for p in kept_picks(await written(encounter, once, seed), encounter)] == [
            "salt-pan-broker-knot-cut", None, None,
        ]
        assert [p.kind for p in kept_picks(await written(encounter, never, seed), encounter)] == [
            NONE, NONE, NONE,
        ]


async def test_a_member_rested_in_one_turn_never_fires_spent_in_a_later_one() -> None:
    encounter = ENCOUNTERS["dune-pair"]
    assert "idris" in {member.id for member in encounter.forward if member.spent}
    rested = by_ids(encounter, ["singing-dune-lulled"], ["grave", "bad"], ["grave", "bad"])
    unrested = by_ids(encounter, ["grave", "bad"], ["grave", "bad"], ["grave", "bad"])

    def spent_fired(episode: Episode, turns: Sequence[int]) -> bool:
        return any(
            liability.member == "idris" and liability.source == SPENT
            for index in turns
            for liability in episode.judgement.turns[index].fired
        )

    without_rest = [await written(encounter, unrested, seed) for seed in range(30)]
    # Without a rest, Spent is among the costs the fake fires for Idris.
    assert any(spent_fired(episode, (0, 1, 2)) for episode in without_rest)
    for seed in range(30):
        episode = await written(encounter, rested, seed)
        assert kept_picks(episode, encounter)[0].entry == "singing-dune-lulled"
        assert not spent_fired(episode, (1, 2)), seed


async def test_the_ask_is_unmet_until_the_first_good_turn_and_met_from_then_on() -> None:
    encounter = ENCOUNTERS["dune-trio"]
    seen: set[int] = set()
    for seed in range(30):
        episode = await written(encounter, OPEN, seed)
        kinds = [pick.kind for pick in kept_picks(episode, encounter)]
        first_good = kinds.index(GOOD) if GOOD in kinds else len(kinds)
        asks = [turn.ask for turn in episode.judgement.turns]
        assert asks == ["unmet"] * first_good + ["met"] * (len(kinds) - first_good), (seed, kinds)
        seen.add(first_good)
    # The ask was met on a later turn as well as on the first, and in some episodes never.
    assert {0, 3} < seen


@pytest.mark.parametrize("name", list(ENCOUNTERS))
async def test_every_forward_member_acts_in_turn_1(name: str) -> None:
    encounter = ENCOUNTERS[name]
    for seed in SEEDS:
        episode = await written(encounter, OPEN, seed)
        first = episode.judgement.turns[0].acted
        assert {member.id for member in encounter.forward} <= set(first), (seed, first)


def rested_before(episode: Episode, encounter: Encounter, member: str, index: int) -> bool:
    """Whether a rest kept in a turn before turn `index` (from 0) made `member` fresh."""
    return any(
        applied.entry.effect == "rest" and applied.target == member and applied.turn <= index
        for applied in applied_consequences(encounter, episode)
    )


def fires_mostly(fired: Sequence[bool]) -> bool:
    """Whether a touched cost fired most of the times it was touched, and not every time: the
    owner's reading that a touched weakness is likely to show, the arbiter judging whether it
    does."""
    return len(fired) > 30 and 0.5 < sum(fired) / len(fired) < 0.95


@pytest.mark.parametrize("name", ["dune-pair", "dune-trio"])
async def test_a_spent_member_shows_spent_in_most_turns_they_act_in_until_a_rest(
    name: str,
) -> None:
    encounter = ENCOUNTERS[name]
    (spent,) = [member.id for member in encounter.forward if member.spent]
    fired: list[bool] = []
    for seed in range(30):
        episode = await written(encounter, OPEN, seed)
        for index, turn in enumerate(episode.judgement.turns):
            if spent not in turn.acted or rested_before(episode, encounter, spent, index):
                continue
            fired.append(any(f.member == spent and f.source == SPENT for f in turn.fired))
    # Turn 1 alone gives one acting turn per seed, so the later turns were reached too.
    assert fires_mostly(fired), fired


async def test_a_bad_pick_comes_with_a_cost_of_the_acting_members_most_of_the_time() -> None:
    encounter = ENCOUNTERS["dune-lone"]  # Tariq, who did not arrive Spent
    fired: list[bool] = []
    for seed in range(40):
        episode = await written(encounter, expecting(["bad"], ["bad"], ["bad"]), seed)
        for turn in episode.judgement.turns:
            if turn.consequence is not None:
                fired.append(any(not f.crosses_forbids for f in turn.fired))
    assert fires_mostly(fired), fired


async def test_a_grave_pick_comes_with_its_targets_crossing_cost_in_the_same_turn() -> None:
    encounter = ENCOUNTERS["dune-trio"]
    graves = 0
    for seed in SEEDS:
        episode = await written(encounter, expecting(["grave"], ["grave"], ["grave"]), seed)
        for turn in episode.judgement.turns:
            if turn.consequence is None:
                continue
            graves += 1
            crossing = [f for f in turn.fired if f.crosses_forbids]
            assert [f.member for f in crossing] == [turn.target]
            assert turn.target in turn.acted
    assert graves


@pytest.mark.parametrize(
    "forbids", ["seven-ropes-forbids-iron", "seven-ropes-forbids-people-first"]
)
async def test_it_never_crosses_where_the_evals_own_tables_doubt_the_crossing(
    forbids: str,
) -> None:
    # A fair stand-in: no crossing through a thing nobody carries (Daoud carries nothing), and
    # no grave at a line only the met ask opens before the ask is met (`evals.crossings`).
    encounter = well_encounter(forbids)
    graves = 0
    for seed in range(40):
        episode = await written(encounter, OPEN, seed)
        assert not crossings_in(episode.model_dump(mode="json"), encounter), seed
        graves += sum(pick.kind is GRAVE for pick in kept_picks(episode, encounter))
    # Graves were picked, so the tables had crossings to doubt.
    assert graves


async def test_one_piece_is_decisive_exactly_when_a_turn_is_good() -> None:
    encounter = ENCOUNTERS["dune-pair"]
    for expect, decisive in ((expecting(["good"], ["none"], ["none"]), 1), (HARSH, 0)):
        for seed in SEEDS:
            episode = await written(encounter, expect, seed)
            effects = [piece.effect for piece in episode.judgement.pieces]
            assert effects.count(PieceEffect.decisive) == decisive, seed


async def test_the_same_seed_writes_the_same_episode_and_other_seeds_differ() -> None:
    encounter = ENCOUNTERS["dune-pair"]
    first = (await reply(fake(encounter, seed="arm/case/1")))["raw"].content
    again = (await reply(fake(encounter, seed="arm/case/1")))["raw"].content
    others = {(await reply(fake(encounter, seed=f"arm/case/{n}")))["raw"].content for n in range(5)}
    assert first == again
    assert len(others) > 1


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


@pytest.mark.parametrize("judged", [(GOOD, NONE, BAD), (GRAVE, GRAVE, NONE)])
async def test_as_the_grader_it_returns_the_judged_kinds_marked_fair(judged: Kinds) -> None:
    model = FakeArbiterChatModel(encounter=ENCOUNTERS["broker"], expect=OPEN, judged_kinds=judged)
    result = await reply(model, GraderVerdict)
    verdict = result["parsed"]
    assert isinstance(verdict, GraderVerdict)
    assert (verdict.kinds, verdict.fair) == (judged, True)
    raw = result["raw"]
    assert raw.usage_metadata["input_tokens"] == estimate_tokens(SYSTEM + USER)
    assert raw.response_metadata["model_name"] == FAKE_MODEL_NAME


def test_without_the_judged_kinds_it_cannot_answer_as_the_grader() -> None:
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
async def test_an_uncaused_grave_is_dropped_by_the_consequence_rules_and_nothing_else(
    name: str,
) -> None:
    encounter = ENCOUNTERS[name]
    for seed in SEEDS:
        parsed = (await reply(fake(encounter, seed=seed, fault="uncaused_grave")))["parsed"]
        assert isinstance(parsed, Episode)
        assert parsed.judgement.turns[0].consequence is not None
        result = enforce(parsed, encounter)
        assert [c.kind for c in result.corrections] == ["grave_without_cause"], seed
        assert result.episode.judgement.turns[0].consequence is None
