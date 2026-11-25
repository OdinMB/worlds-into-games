"""Applying a resolved encounter to the run: wounds, the Lost and their items, items gone and
gained, weariness, spend, the record kept, and the run's end."""

from collections.abc import Sequence

from narrative_rogue.arbiter import AppliedConsequence, Resolution
from narrative_rogue.arbiter.resolve import Timing
from narrative_rogue.run.aftermath import apply_resolution, record_spend
from narrative_rogue.run.state import CrewState, RecordedConsequence, RunState, SetOut, Spend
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
SCOUT = extra("test-scout", "good", "scout")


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


def test_weariness_is_cleared_for_everyone():
    crew = tuple(member.model_copy(update={"weary": True}) for member in PLAIN_CREW)
    after = applied_to(at_seven_ropes(crew), set_out("halima"), resolution())
    assert not any(member.weary for member in after.crew)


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
        [AppliedConsequence(1, SCOUT, None), AppliedConsequence(2, WOUND, "halima")],
        gone=["hem-needle"],
    )
    record = applied_to(state, chosen, told).history[-1]
    assert record.index == 0
    assert record.challenge == "seven-ropes"
    assert record.set_out == chosen
    assert (record.hook, record.hook_subject) == ("seven-ropes-knows-nobody", None)
    assert record.episode == EPISODE
    assert record.consequences == (
        RecordedConsequence(turn=1, entry=SCOUT.id, target=None),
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


def test_an_untold_threshold_changes_only_the_spend():
    state = at_seven_ropes()
    after = record_spend(state, SPEND)
    assert after == state.model_copy(update={"spend": state.spend.plus(SPEND)})
