"""Applying a resolved encounter to the run: wounds, the Lost and their items, items gone and
gained, the resting place it opens and the visit before kept, spend, the record kept, and the
run's end, the player's leaving included."""

from collections.abc import Sequence

import pytest

from narrative_rogue.arbiter import AppliedConsequence, Resolution
from narrative_rogue.arbiter.resolve import Timing
from narrative_rogue.run.aftermath import apply_resolution, leave, record_spend
from narrative_rogue.run.state import (
    CrewState,
    RecordedConsequence,
    RestStop,
    RunEnd,
    RunState,
    SetOut,
    Spend,
    TradeTaken,
)
from narrative_rogue.run.threshold import encounter_setup
from tests.arbiter_support import extra, make_episode
from tests.run_support import PLAIN_CREW, at_seven_ropes, set_out, shipped_content

CONTENT = shipped_content()
EPISODE = make_episode()
SPEND = Spend(calls=2, dollars=0.004, unreported=1)

WOUND = extra("test-wound", "bad", "wound", card="torn-sole")
SECOND_WOUND = extra("test-second-wound", "bad", "wound", card="cracked-ribs")
GRAVE_LOST = extra("test-lost", "grave", "lost")
ITEM_LOST = extra("test-item-lost", "bad", "item-lost")
SPOIL = extra("test-spoil", "good", "item-gained", item="palm-rope")


def resolution(
    applied: Sequence[AppliedConsequence] = (),
    *,
    lost: Sequence[str] = (),
    gone: Sequence[str] = (),
) -> Resolution:
    return Resolution(
        raw_episode=EPISODE,
        episode=EPISODE,
        corrections=(),
        consequences=tuple(applied),
        members_lost=tuple(lost),
        items_gone=tuple(gone),
        usage=None,
        timing=Timing(first_token_s=None, first_text_s=None, first_beat_s=None, total_s=1.0),
    )


def applied_to(
    state: RunState,
    chosen: SetOut,
    told: Resolution,
) -> RunState:
    setup = encounter_setup(state, CONTENT, chosen)
    return apply_resolution(state, setup, chosen, told, attempts=2, spend=SPEND)


def member(state: RunState, member_id: str) -> CrewState:
    found = state.member(member_id)
    assert found is not None
    return found


def test_a_wound_adds_its_card_to_its_member():
    state = at_seven_ropes()
    after = applied_to(
        state, set_out("halima"), resolution([AppliedConsequence(1, WOUND, "halima")])
    )
    assert member(after, "halima").wounds == ("torn-sole",)
    assert member(after, "halima").walking


def test_a_member_lost_to_a_second_wound_stays_behind_and_their_item_joins_the_spares():
    crew = (CrewState(member="halima", item="hem-needle", wounds=("torn-sole",)), *PLAIN_CREW[1:])
    state = at_seven_ropes(crew)
    told = resolution([AppliedConsequence(2, SECOND_WOUND, "halima")], lost=["halima"])
    after = applied_to(state, set_out("halima", "musa"), told)
    halima = member(after, "halima")
    assert halima.lost_at == 0
    assert halima.wounds == ("torn-sole", "cracked-ribs")
    assert halima.item is None
    assert after.spares == (*state.spares, "hem-needle")


def test_a_member_taken_by_a_grave_loss_keeps_nothing_that_left_in_the_encounter():
    state = at_seven_ropes()
    told = resolution(
        [AppliedConsequence(3, GRAVE_LOST, "halima")], lost=["halima"], gone=["hem-needle"]
    )
    after = applied_to(state, set_out("halima"), told)
    assert member(after, "halima").lost_at == 0
    assert member(after, "halima").item is None
    assert after.spares == state.spares


def test_an_item_gone_leaves_its_holders_hand():
    state = at_seven_ropes()
    told = resolution([AppliedConsequence(1, ITEM_LOST, "blue-beads")], gone=["blue-beads"])
    after = applied_to(state, set_out("halima", "musa"), told)
    assert member(after, "musa").item is None
    assert member(after, "halima").item == "hem-needle"


def test_an_item_spent_on_the_ask_leaves_its_holders_hand_too():
    state = at_seven_ropes()
    after = applied_to(state, set_out("halima"), resolution(gone=["hem-needle"]))
    assert member(after, "halima").item is None


def test_a_spoil_joins_the_spares_and_a_second_copy_is_kept():
    state = at_seven_ropes()
    told = resolution(
        [AppliedConsequence(1, SPOIL, None), AppliedConsequence(3, SPOIL, None)]
    )
    after = applied_to(state, set_out("halima"), told)
    assert after.spares == (*state.spares, "palm-rope", "palm-rope")
    assert after.history[-1].items_gained == ("palm-rope", "palm-rope")


VISIT = RestStop(
    place="salt-market",
    taken=(TradeTaken(action="salt-market-smiths-row", paid="palm-rope"),),
)


def standing_before(position: int) -> RunState:
    """A run before the Well of Seven Ropes, moved to `position` on the rolled road with that
    threshold's resting place kept."""
    state = at_seven_ropes()
    seven_ropes = state.road[0].model_copy(update={"rest": state.road[position].rest})
    road = (*state.road[:position], seven_ropes, *state.road[position + 1 :])
    return state.model_copy(update={"road": road, "position": position})


def test_the_visit_before_moves_into_the_record():
    state = at_seven_ropes().model_copy(update={"rest": VISIT})
    after = applied_to(state, set_out("halima"), resolution())
    assert after.history[-1].rest == VISIT
    assert after.rest is None


def test_a_resting_place_opens_only_before_a_threshold_the_road_brings_one_to():
    opened: list[int] = []
    for position in range(len(at_seven_ropes().road) - 1):
        state = standing_before(position)
        after = applied_to(state, set_out("halima"), resolution())
        place = state.road[position + 1].rest
        assert after.rest == (RestStop(place=place) if place else None)
        if after.rest is not None:
            opened.append(after.position)
    assert opened
    assert opened == [index for index, threshold in enumerate(state.road) if threshold.rest]


def test_no_resting_place_opens_once_the_run_has_ended():
    state = _lost(standing_before(2), "daoud", "selma")
    assert state.road[3].rest is not None
    after = applied_to(state, set_out("halima"), resolution([], lost=["halima"]))
    assert after.ended is not None
    assert after.rest is None


def test_the_spend_is_added_and_the_road_moves_on():
    state = at_seven_ropes()
    after = applied_to(state, set_out("halima"), resolution())
    assert after.spend == state.spend.plus(SPEND)
    assert after.position == state.position + 1
    assert after.ended is None


def test_the_record_holds_the_episode_the_hook_and_what_stood():
    state = at_seven_ropes()
    chosen = set_out("halima")
    told = resolution(
        [AppliedConsequence(1, SPOIL, None), AppliedConsequence(2, WOUND, "halima")],
        gone=["hem-needle"],
    )
    record = applied_to(state, chosen, told).history[-1]
    assert record.index == 0
    assert record.challenge == "seven-ropes"
    assert record.set_out == chosen
    assert (record.hook, record.hook_subject) == ("seven-ropes-knows-nobody", None)
    assert record.episode == EPISODE
    assert record.consequences == (
        RecordedConsequence(turn=1, entry=SPOIL.id, target=None),
        RecordedConsequence(turn=2, entry=WOUND.id, target="halima"),
    )
    assert record.items_gone == ("hem-needle",)
    assert record.attempts == 2
    assert record.spend == SPEND


def _lost(state: RunState, *member_ids: str) -> RunState:
    crew = tuple(
        member.model_copy(update={"lost_at": 0}) if member.member in member_ids else member
        for member in state.crew
    )
    return state.model_copy(update={"crew": crew})


def test_the_run_ends_when_fewer_than_three_walk():
    state = _lost(at_seven_ropes(), "daoud", "selma")
    after = applied_to(state, set_out("halima"), resolution([], lost=["halima"]))
    assert after.ended is not None
    assert (after.ended.reason, after.ended.at) == ("too-few-walk", 0)


def test_the_run_ends_when_the_road_is_walked():
    state = at_seven_ropes()
    last = state.model_copy(update={"road": state.road[:1]})
    after = applied_to(last, set_out("halima"), resolution())
    assert after.ended is not None
    assert (after.ended.reason, after.ended.at) == ("arrived", 0)


def test_too_few_walking_wins_over_the_road_ending():
    state = _lost(at_seven_ropes(), "daoud", "selma")
    last = state.model_copy(update={"road": state.road[:1]})
    after = applied_to(last, set_out("halima"), resolution([], lost=["halima"]))
    assert after.ended is not None
    assert after.ended.reason == "too-few-walk"


def test_an_untold_threshold_adds_its_spend_and_closes_the_visit_with_what_it_holds():
    state = at_seven_ropes().model_copy(update={"rest": VISIT})
    after = record_spend(state, SPEND)
    assert after.rest == VISIT.model_copy(update={"closed": True})
    assert after == state.model_copy(update={"spend": state.spend.plus(SPEND), "rest": after.rest})


def test_an_untold_threshold_away_from_a_resting_place_only_adds_its_spend():
    state = at_seven_ropes()
    assert record_spend(state, SPEND) == state.model_copy(
        update={"spend": state.spend.plus(SPEND)}
    )


def test_leaving_ends_an_open_run_where_it_stands():
    state = at_seven_ropes().model_copy(update={"position": 3})
    after = leave(state)
    assert after.ended == RunEnd(reason="left", at=3)
    assert after.next_threshold is None
    assert after == state.model_copy(update={"ended": after.ended})


def test_leaving_refuses_a_run_that_has_ended():
    ended = at_seven_ropes().model_copy(update={"ended": RunEnd(reason="arrived", at=7)})
    with pytest.raises(ValueError, match="ended"):
        leave(ended)
