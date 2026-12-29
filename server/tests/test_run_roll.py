"""Rolling a run: the road, each threshold's parts, conditions and rumour, the resting places on
it, the crew the player picked or the seed drew, each holding the item they bring, and the rites
and customs the run starts knowing; every random choice drawn from the run's seed."""

import shutil
from itertools import combinations
from pathlib import Path

import pytest
import yaml

from tests.arbiter_support import fixture_content
from tests.run_support import five, rolled, roster_ids, shipped_content, stance
from worlds_into_games.arbiter import (
    Beliefs,
    EncounterSetup,
    ForwardPick,
    Loadout,
    RosterEntry,
    assemble_encounter,
)
from worlds_into_games.content.library import Content
from worlds_into_games.content.loader import DEFAULT_SETTING_DIR, load_content
from worlds_into_games.content.models import SLOT_NAMES
from worlds_into_games.run.roll import (
    MAX_FALSE_RUMOURS,
    RESTS_EVERY,
    ROAD_LENGTH,
    START_CUSTOMS,
    START_RITES,
    CrewRefused,
    new_run,
    rng_for,
    shortages,
)
from worlds_into_games.run.state import CREW_SIZE, RunState, ThresholdRoll

CONTENT = shipped_content()
SEEDS = range(60)
# Enough seeds for every set of resting places a road may draw to come up on the shipped content.
DRAW_SEEDS = range(300)


def _rolled_part(state: RunState) -> dict[str, object]:
    return state.model_dump(include={"road", "crew", "spares", "rites", "customs"})


def test_the_same_seed_and_crew_roll_the_same_run():
    assert _rolled_part(rolled(11)) == _rolled_part(rolled(11))


def test_different_seeds_roll_different_roads():
    roads = {tuple(t.challenge for t in rolled(seed).road) for seed in range(10)}
    assert len(roads) > 1


def test_the_road_walks_distinct_challenges_and_the_shipped_pool_is_long_enough():
    assert len(CONTENT.challenges) >= ROAD_LENGTH
    road = rolled().road
    assert len(road) == ROAD_LENGTH
    assert len({threshold.challenge for threshold in road}) == ROAD_LENGTH


def test_a_road_longer_than_the_pool_is_refused():
    with pytest.raises(ValueError, match="challenges"):
        new_run(CONTENT, seed=1, crew=five(), road_length=len(CONTENT.challenges) + 1)


def test_content_too_small_for_a_run_is_told_every_reason_at_once():
    small = fixture_content()
    reasons = shortages(small)
    assert reasons == (
        f"a road of {ROAD_LENGTH} needs {ROAD_LENGTH} challenges; the content has 2",
        f"a run needs {CREW_SIZE} crew members; the content has 4",
    )
    with pytest.raises(ValueError) as refused:
        new_run(small, seed=1, crew=None)
    assert all(reason in str(refused.value) for reason in reasons)


def test_a_setting_with_nothing_in_it_lacks_each_kind_of_piece_a_run_needs():
    reasons = shortages(Content([], "", CONTENT.setting))
    lacked = ("challenges", "crew", "resting places", "tend", "rites", "customs", "stance")
    assert len(reasons) == len(lacked)
    for reason, kind in zip(reasons, lacked, strict=True):
        assert kind in reason


def test_the_shipped_content_is_large_enough_for_a_run():
    assert shortages(CONTENT) == ()


def test_every_rolled_variant_belongs_to_its_slot_of_its_challenge():
    for seed in SEEDS:
        for threshold in rolled(seed).road:
            challenge = CONTENT.challenges[threshold.challenge]
            for slot in SLOT_NAMES:
                variants = getattr(challenge, slot).variants
                assert threshold.rolled.of(slot) in {variant.id for variant in variants}


def test_each_threshold_has_one_or_two_conditions_at_most_one_per_family():
    counts: set[int] = set()
    for seed in SEEDS:
        for threshold in rolled(seed).road:
            families = [CONTENT.conditions[c].family for c in threshold.conditions]
            counts.add(len(families))
            assert len(families) == len(set(families))
    assert counts == {1, 2}


def _false_rumours(state: RunState) -> int:
    false = 0
    for threshold in state.road:
        rolled_ids = {threshold.rolled.of(slot) for slot in SLOT_NAMES}
        for rumour_id in threshold.rumours:
            assert CONTENT.owner_of(rumour_id) == threshold.challenge
            false += CONTENT.rumours[rumour_id].variant not in rolled_ids
    return false


def test_a_run_hears_at_most_two_false_rumours_and_some_runs_hear_them():
    false_counts = [_false_rumours(rolled(seed)) for seed in SEEDS]
    assert max(false_counts) == MAX_FALSE_RUMOURS
    heard = [len(t.rumours) for seed in SEEDS for t in rolled(seed).road]
    assert set(heard) == {0, 1}


def test_a_resting_place_stands_before_every_third_threshold_after_the_first_never_twice():
    every_third = list(range(RESTS_EVERY, ROAD_LENGTH, RESTS_EVERY))
    assert every_third
    for seed in SEEDS:
        road = rolled(seed).road
        assert [index for index, threshold in enumerate(road) if threshold.rest] == every_third
        places = [threshold.rest for threshold in road if threshold.rest]
        assert len(set(places)) == len(places)
        assert all(place in CONTENT.resting_places for place in places)


def test_every_resting_place_comes_up_on_some_road():
    drawn = {threshold.rest for seed in SEEDS for threshold in rolled(seed).road}
    assert drawn - {None} == set(CONTENT.resting_places)


def test_content_with_too_few_resting_places_for_the_road_is_refused(tmp_path):
    setting = tmp_path / "setting"
    shutil.copytree(DEFAULT_SETTING_DIR, setting)
    places = setting / "resting_places.yaml"
    only_one = yaml.safe_load(places.read_text(encoding="utf-8"))[:1]
    places.write_text(yaml.safe_dump(only_one, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match="resting place"):
        new_run(load_content(setting), seed=1, crew=five())


def _rest_places(road: tuple[ThresholdRoll, ...]) -> list[str]:
    return [threshold.rest for threshold in road if threshold.rest]


def test_a_road_draws_every_set_of_resting_places_holding_a_tend_and_no_other():
    places = CONTENT.resting_places
    per_road = len(range(RESTS_EVERY, ROAD_LENGTH, RESTS_EVERY))
    every_draw = {frozenset(draw) for draw in combinations(places, per_road)}
    with_a_tend = {draw for draw in every_draw if any(places[p].offers_tend for p in draw)}
    assert with_a_tend < every_draw, "every draw holds a tend here, so the rule cannot bite"
    assert {frozenset(_rest_places(rolled(seed).road)) for seed in DRAW_SEEDS} == with_a_tend


def test_a_seed_whose_first_draw_holds_a_tend_keeps_its_places():
    pool = sorted(CONTENT.resting_places)
    per_road = len(range(RESTS_EVERY, ROAD_LENGTH, RESTS_EVERY))
    kept = 0
    for seed in DRAW_SEEDS:
        first = rng_for(seed, "rests").sample(pool, per_road)
        if any(CONTENT.resting_places[place].offers_tend for place in first):
            assert _rest_places(rolled(seed).road) == first
            kept += 1
    assert kept


def _free_recon_in_place_of(action: dict[str, object]) -> dict[str, object]:
    return {
        **action,
        "id": f"{action['id']}-recon",
        "cost": 0,
        "effect": {"kind": "recon", "reveals": "clue", "ahead": 1},
    }


def _setting_tending_only_at(tmp_path: Path, keeper: str | None) -> Path:
    """A copy of the shipped setting in which only the place `keeper` (None: no place) offers a
    tend: every other place's tend actions become free recon."""
    setting = tmp_path / "setting"
    shutil.copytree(DEFAULT_SETTING_DIR, setting)
    path = setting / "resting_places.yaml"
    places = yaml.safe_load(path.read_text(encoding="utf-8"))
    for place in places:
        if place["id"] != keeper:
            place["actions"] = [
                _free_recon_in_place_of(action) if action["effect"]["kind"] == "tend" else action
                for action in place["actions"]
            ]
    path.write_text(yaml.safe_dump(places, sort_keys=False), encoding="utf-8")
    return setting


def test_where_one_place_alone_tends_every_road_draws_it_beside_each_other_place(tmp_path):
    keeper = next(place.id for place in CONTENT.resting_places.values() if place.offers_tend)
    content = load_content(_setting_tending_only_at(tmp_path, keeper))
    beside: set[str] = set()
    for seed in SEEDS:
        places = _rest_places(new_run(content, seed=seed, crew=five()).road)
        assert keeper in places
        beside.update(places)
    assert beside - {keeper} == set(CONTENT.resting_places) - {keeper}


def test_content_where_no_resting_place_tends_is_refused(tmp_path):
    content = load_content(_setting_tending_only_at(tmp_path, None))
    with pytest.raises(ValueError, match="tend"):
        new_run(content, seed=1, crew=five())


def test_a_road_too_short_for_a_resting_place_rolls_where_no_place_tends(tmp_path):
    content = load_content(_setting_tending_only_at(tmp_path, None))
    road = new_run(content, seed=1, crew=five(), road_length=RESTS_EVERY).road
    assert len(road) == RESTS_EVERY
    assert _rest_places(road) == []


def test_a_run_starts_knowing_a_few_distinct_rites_and_customs_drawn_from_the_seed():
    for seed in SEEDS:
        state = rolled(seed)
        assert len(set(state.rites)) == START_RITES
        assert len(set(state.customs)) == START_CUSTOMS
        assert set(state.rites) <= set(CONTENT.rites)
        assert set(state.customs) <= set(CONTENT.customs)
    assert len({rolled(seed).rites for seed in SEEDS}) > 1
    assert len({rolled(seed).customs for seed in SEEDS}) > 1


def test_the_crew_pick_never_moves_the_rites_and_customs():
    first, second = rolled(3, roster_ids()[:5]), rolled(3, roster_ids()[5:])
    assert first.rites
    assert first.customs
    assert (first.rites, first.customs) == (second.rites, second.customs)


def _holding_their_own(state: RunState) -> bool:
    """Whether each member of the run's crew holds the item they bring (ADR-0037)."""
    return all(member.item == CONTENT.crew[member.member].starting_item for member in state.crew)


def test_the_picked_five_are_the_crew_in_roster_order_each_holding_their_own_item():
    picked = tuple(reversed(roster_ids()[3:8]))
    state = rolled(crew=picked)
    assert tuple(member.member for member in state.crew) == roster_ids()[3:8]
    assert _holding_their_own(state)
    assert state.spares == ()


def test_a_drawn_crew_hold_their_own_items_and_the_run_has_no_spares():
    for seed in range(10):
        state = new_run(CONTENT, seed=seed, crew=None)
        assert _holding_their_own(state)
        assert state.spares == ()


def test_the_pick_order_does_not_change_the_run():
    picked = roster_ids()[2:7]
    assert _rolled_part(rolled(5, picked)) == _rolled_part(rolled(5, tuple(reversed(picked))))


def test_the_crew_pick_never_moves_the_road():
    assert rolled(3, roster_ids()[:5]).road == rolled(3, roster_ids()[5:]).road


def test_randomize_draws_five_distinct_members_from_the_seed():
    drawn = new_run(CONTENT, seed=9, crew=None)
    again = new_run(CONTENT, seed=9, crew=None)
    ids = [member.member for member in drawn.crew]
    assert len(set(ids)) == CREW_SIZE
    assert ids == [member.member for member in again.crew]
    crews = {tuple(m.member for m in new_run(CONTENT, seed=s, crew=None).crew) for s in SEEDS}
    assert len(crews) > 1


@pytest.mark.parametrize(
    ("crew", "named"),
    [
        pytest.param(lambda ids: ids[:4], "not 4", id="four"),
        pytest.param(lambda ids: ids[:6], "not 6", id="six"),
        pytest.param(lambda ids: (*ids[:4], ids[0]), "twice", id="repeated"),
        pytest.param(lambda ids: (*ids[:4], "no-such-member"), "no-such-member", id="unknown"),
    ],
)
def test_a_pick_that_is_not_five_distinct_crew_members_is_refused(crew, named):
    with pytest.raises(CrewRefused) as caught:
        new_run(CONTENT, seed=1, crew=crew(roster_ids()))
    assert any(named in problem for problem in caught.value.problems)


def test_streams_for_different_places_are_independent():
    first = rng_for(4, 0, "parts")
    first.random()
    first.random()
    assert rng_for(4, 0, "hook").random() == rng_for(4, 0, "hook").random()
    assert rng_for(4, 0, "parts").random() != rng_for(4, 1, "parts").random()


def test_every_threshold_of_a_rolled_run_assembles_for_a_simple_loadout():
    for seed in range(10):
        state = rolled(seed)
        member = state.crew[0]
        items = (member.item,) if member.item else ()
        roster = tuple(RosterEntry(member=m.member) for m in state.crew)
        for threshold in state.road:
            setup = EncounterSetup(
                challenge=threshold.challenge,
                rolled=threshold.rolled,
                conditions=threshold.conditions,
                beliefs=Beliefs(rumours=threshold.rumours),
                roster=roster,
                loadout=Loadout(
                    forward=(ForwardPick(member=member.member, stance=stance(), items=items),)
                ),
            )
            assert assemble_encounter(CONTENT, setup).challenge.id == threshold.challenge
