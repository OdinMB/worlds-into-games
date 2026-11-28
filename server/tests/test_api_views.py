"""What the player sees of a run: each crew member's standing, the run's phase, the night, what
the crew know of the threshold ahead, and the nights kept in the History."""

from narrative_rogue.api.views import run_view
from narrative_rogue.run.state import (
    CrewState,
    HeardClue,
    Night,
    RunEnd,
    ScoutJob,
    TendJob,
    ThresholdRecord,
)
from tests.arbiter_support import make_episode
from tests.run_support import PLAIN_CREW, at_seven_ropes, set_out, shipped_content

CONTENT = shipped_content()
SEVEN_ROPES = CONTENT.challenges["seven-ropes"]


def test_each_member_stands_lost_wounded_or_fresh_in_that_order_whatever_job_they_work():
    crew = (
        CrewState(member="halima", wounds=("torn-sole",), lost_at=0),
        CrewState(member="musa", wounds=("torn-sole",)),
        CrewState(member="daoud", scars=("hard-soled",)),
        CrewState(member="selma", scars=("hard-soled",)),
        PLAIN_CREW[4],
    )
    night = Night(
        jobs=(
            ScoutJob(member="halima", part="asks"),
            TendJob(member="musa", patient="musa", wound="cracked-ribs"),
            ScoutJob(member="daoud", part="forbids"),
        )
    )
    state = at_seven_ropes(crew).model_copy(update={"night": night})
    view = run_view(state, CONTENT, telling=False)
    assert [member.status for member in view.crew] == [
        "lost",
        "wounded",
        "fresh",
        "fresh",
        "fresh",
    ]


def test_the_phase_is_telling_while_told_else_ended_or_night():
    state = at_seven_ropes()
    ended = state.model_copy(update={"ended": RunEnd(reason="arrived", at=7)})
    assert run_view(state, CONTENT, telling=True).phase == "telling"
    assert run_view(state, CONTENT, telling=False).phase == "night"
    assert run_view(ended, CONTENT, telling=False).phase == "ended"
    assert run_view(ended, CONTENT, telling=False).next is None


def test_the_night_is_shown_until_the_run_ends_and_a_settlement_comes_after_every_third():
    state = at_seven_ropes()
    night = run_view(state, CONTENT, telling=False).night
    assert night is not None
    assert (night.settlement, night.slots, night.jobs_left) == (False, 2, 2)
    settled = run_view(state.model_copy(update={"position": 3}), CONTENT, telling=False).night
    assert settled is not None and settled.settlement
    ended = state.model_copy(update={"ended": RunEnd(reason="arrived", at=7)})
    assert run_view(ended, CONTENT, telling=False).night is None


def test_the_view_names_the_camps_on_the_road_that_are_settlements():
    state = at_seven_ropes()
    assert len(state.road) == 8
    assert run_view(state, CONTENT, telling=False).settlements == (3, 6)


def test_the_night_counts_its_jobs_and_the_waivers_left():
    night = Night(
        job_change=1,
        waivers=2,
        jobs=(TendJob(member="musa", patient="musa", wound="torn-sole"),),
        clues=(HeardClue(member="selma", clue="seven-ropes-clue-worn-lip"),),
    )
    view = run_view(at_seven_ropes().model_copy(update={"night": night}), CONTENT, telling=False)
    assert view.night is not None
    assert (view.night.slots, view.night.jobs_left, view.night.waivers_left) == (3, 2, 1)
    assert view.night.asked == "selma"
    assert not view.night.closed
    closed = at_seven_ropes().model_copy(update={"night": Night(closed=True)})
    closed_night = run_view(closed, CONTENT, telling=False).night
    assert closed_night is not None and closed_night.closed


def test_the_parts_face_up_show_their_facts_and_the_rest_stay_face_down():
    state = at_seven_ropes().model_copy(update={"night": Night(face_up=("third",))})
    ahead = run_view(state, CONTENT, telling=False).next
    assert ahead is not None
    assert [part.slot for part in ahead.face_up] == ["third"]
    assert ahead.face_up[0].facts == SEVEN_ROPES.third.variants[0].facts
    assert ahead.face_up[0].label == SEVEN_ROPES.third.name
    assert [part.slot for part in ahead.face_down] == ["asks", "forbids"]


def test_a_heard_clue_is_shown_by_its_wording_and_who_told_it():
    clue = SEVEN_ROPES.forbids.variants[0].clues[0]
    night = Night(clues=(HeardClue(member="selma", clue=clue.id),))
    ahead = run_view(at_seven_ropes().model_copy(update={"night": night}), CONTENT, telling=False)
    assert ahead.next is not None
    assert [(c.member, c.wording) for c in ahead.next.clues] == [("selma", clue.wording)]


def test_the_history_keeps_the_night_before_each_threshold():
    state = at_seven_ropes()
    clue = SEVEN_ROPES.asks.variants[0].clues[0]
    night = Night(
        jobs=(ScoutJob(member="daoud", part="forbids"),),
        clues=(HeardClue(member="selma", clue=clue.id),),
    )
    record = ThresholdRecord(
        index=0,
        challenge="seven-ropes",
        night=night,
        set_out=set_out("halima"),
        hook=None,
        hook_subject=None,
        episode=make_episode(),
        consequences=(),
        members_lost=(),
        items_gone=(),
        items_gained=(),
        attempts=1,
        spend=state.spend,
    )
    crossed = state.model_copy(update={"history": (record,), "position": 1})
    entry = run_view(crossed, CONTENT, telling=False).history[0]
    assert [(job.kind, job.member, job.part) for job in entry.jobs] == [
        ("scout", "daoud", "forbids")
    ]
    assert [c.wording for c in entry.clues] == [clue.wording]
