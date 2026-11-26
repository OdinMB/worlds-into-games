"""The night before a threshold: its job slots, Scout and Tend, asking what a member remembers,
and exchanging items, each a pure step to the next run state or a refusal with every problem."""

import pytest

from narrative_rogue.content.models import SLOT_NAMES, SlotName
from narrative_rogue.run.night import (
    NightRefused,
    ask,
    assign_job,
    exchange,
    is_settlement,
    job_slots,
)
from narrative_rogue.run.state import (
    CrewState,
    HeardClue,
    Job,
    Night,
    RunEnd,
    RunState,
    ScoutJob,
    TendJob,
)
from tests.run_support import PLAIN_CREW, at_seven_ropes, shipped_content

CONTENT = shipped_content()
SEVEN_ROPES = CONTENT.challenges["seven-ropes"]

# Musa holds a torn sole unscarred; the rest of the plain crew are whole.
WOUNDED_MUSA = CrewState(member="musa", item="blue-beads", wounds=("torn-sole",))


def crew_with(*members: CrewState) -> tuple[CrewState, ...]:
    """The plain crew with the given members in place of theirs."""
    replaced = {member.member: member for member in members}
    return tuple(replaced.get(member.member, member) for member in PLAIN_CREW)


def tonight(state: RunState, **night: object) -> RunState:
    return state.model_copy(update={"night": Night.model_validate(night)})


def member(state: RunState, member_id: str) -> CrewState:
    found = state.member(member_id)
    assert found is not None
    return found


def refusal_of(action: object) -> tuple[str, ...]:
    assert callable(action)
    with pytest.raises(NightRefused) as caught:
        action()
    return caught.value.problems


def job_refusal(state: RunState, job: Job) -> tuple[str, ...]:
    return refusal_of(lambda: assign_job(state, CONTENT, job))


def scout(member_id: str, part: SlotName = "asks") -> ScoutJob:
    return ScoutJob(member=member_id, part=part)


def tend(
    member_id: str, patient: str, wound: str = "torn-sole", item: str | None = None
) -> TendJob:
    return TendJob(member=member_id, patient=patient, wound=wound, item=item)


# --- slots ---------------------------------------------------------------------------------------


def test_a_wild_camp_has_two_jobs_and_a_settlement_three():
    state = at_seven_ropes()
    assert job_slots(state) == 2
    assert [position for position in range(8) if is_settlement(position)] == [3, 6]
    assert job_slots(state.model_copy(update={"position": 3})) == 3
    assert job_slots(state.model_copy(update={"position": 6})) == 3


def test_a_carried_job_change_moves_the_slots_but_never_below_one():
    state = at_seven_ropes()
    assert job_slots(tonight(state, job_change=1)) == 3
    assert job_slots(tonight(state, job_change=-1)) == 1
    assert job_slots(tonight(state, job_change=-3)) == 1


# --- Scout ---------------------------------------------------------------------------------------


def test_a_scout_turns_its_part_face_up_and_takes_a_slot():
    after = assign_job(at_seven_ropes(), CONTENT, scout("halima", "forbids"))
    assert after.night.face_up == ("forbids",)
    assert after.night.workers == ("halima",)
    assert job_slots(after) - len(after.night.jobs) == 1


def test_a_scout_of_a_part_already_face_up_is_refused():
    state = tonight(at_seven_ropes(), face_up=("asks",))
    assert any("face-up" in problem for problem in job_refusal(state, scout("halima", "asks")))


def test_a_wounded_member_cannot_scout():
    state = at_seven_ropes(crew_with(WOUNDED_MUSA))
    assert any("musa" in problem for problem in job_refusal(state, scout("musa")))


def test_a_member_already_on_a_job_cannot_take_another():
    state = assign_job(at_seven_ropes(), CONTENT, scout("halima", "asks"))
    assert any("halima" in p for p in job_refusal(state, scout("halima", "forbids")))


def test_a_member_who_stayed_behind_cannot_work_a_job():
    state = at_seven_ropes(crew_with(CrewState(member="halima", lost_at=0)))
    assert any("halima" in problem for problem in job_refusal(state, scout("halima")))


def test_no_job_is_taken_once_the_slots_are_filled():
    state = at_seven_ropes()
    state = assign_job(state, CONTENT, scout("halima", "asks"))
    state = assign_job(state, CONTENT, scout("musa", "forbids"))
    assert any("slot" in problem for problem in job_refusal(state, scout("daoud", "third")))


# --- Tend ----------------------------------------------------------------------------------------


def test_tending_turns_the_wound_into_its_scar_and_takes_one_copy_of_a_spare():
    state = at_seven_ropes(crew_with(WOUNDED_MUSA)).model_copy(
        update={"spares": ("palm-rope", "salt-cake", "palm-rope")}
    )
    after = assign_job(state, CONTENT, tend("halima", "musa", item="palm-rope"))
    assert member(after, "musa").wounds == ()
    assert member(after, "musa").scars == ("hard-soled",)
    assert after.spares == ("salt-cake", "palm-rope")
    assert after.night.workers == ("halima",)


def test_a_waiver_pays_for_the_tend_and_no_item_leaves():
    state = tonight(at_seven_ropes(crew_with(WOUNDED_MUSA)), waivers=1)
    after = assign_job(state, CONTENT, tend("musa", "musa"))
    assert member(after, "musa").scars == ("hard-soled",)
    assert after.spares == state.spares
    assert after.night.waivers_left == 0


def test_a_tend_with_neither_item_nor_waiver_is_refused():
    state = at_seven_ropes(crew_with(WOUNDED_MUSA))
    assert job_refusal(state, tend("halima", "musa"))


def test_a_tend_paid_with_an_item_not_among_the_spares_is_refused():
    state = at_seven_ropes(crew_with(WOUNDED_MUSA))
    problems = job_refusal(state, tend("halima", "musa", item="hem-needle"))
    assert any("hem-needle" in problem for problem in problems)


def test_a_tend_that_names_an_item_while_a_waiver_is_left_is_refused():
    state = tonight(at_seven_ropes(crew_with(WOUNDED_MUSA)), waivers=1)
    spare = state.spares[0]
    assert any(spare in p for p in job_refusal(state, tend("halima", "musa", item=spare)))


def test_a_wounded_worker_may_tend_only_themselves():
    wounded_halima = CrewState(member="halima", item="hem-needle", wounds=("cracked-ribs",))
    state = tonight(at_seven_ropes(crew_with(wounded_halima, WOUNDED_MUSA)), waivers=1)
    assert any("halima" in p for p in job_refusal(state, tend("halima", "musa")))
    after = assign_job(state, CONTENT, tend("halima", "halima", wound="cracked-ribs"))
    assert member(after, "halima").scars == ("ribs-knit-crooked",)


def test_a_patient_without_that_wound_is_refused():
    state = tonight(at_seven_ropes(crew_with(WOUNDED_MUSA)), waivers=1)
    assert any("daoud" in p for p in job_refusal(state, tend("halima", "daoud")))
    assert job_refusal(state, tend("halima", "musa", wound="cracked-ribs"))


# --- asking what a member remembers --------------------------------------------------------------


def _rolled_clues(state: RunState, slots: tuple[SlotName, ...]) -> set[str]:
    threshold = state.road[state.position]
    return {
        clue.id for slot in slots for clue in CONTENT.variants[threshold.rolled.of(slot)].clues
    }


def test_asking_gives_a_clue_of_a_face_down_parts_rolled_variant():
    state = tonight(at_seven_ropes(), face_up=("asks",))
    after = ask(state, CONTENT, "selma")
    assert len(after.night.clues) == 1
    heard = after.night.clues[0]
    assert heard.member == "selma"
    assert heard.clue in _rolled_clues(state, ("forbids", "third"))
    assert after.night.asked == "selma"
    assert ask(state, CONTENT, "selma") == after


def test_the_member_asked_works_no_job_and_is_not_weary():
    after = ask(at_seven_ropes(), CONTENT, "selma")
    assert "selma" not in after.night.workers
    assert after.night.jobs == ()


def test_only_one_member_is_asked_a_night():
    state = ask(at_seven_ropes(), CONTENT, "selma")
    assert refusal_of(lambda: ask(state, CONTENT, "nour"))


def test_nothing_is_asked_once_every_part_is_face_up():
    state = tonight(at_seven_ropes(), face_up=SLOT_NAMES)
    assert refusal_of(lambda: ask(state, CONTENT, "selma"))


def test_a_member_who_stayed_behind_cannot_be_asked():
    state = at_seven_ropes(crew_with(CrewState(member="selma", lost_at=0)))
    assert any("selma" in p for p in refusal_of(lambda: ask(state, CONTENT, "selma")))


# --- exchanging items ----------------------------------------------------------------------------


def test_a_spare_goes_into_an_empty_hand():
    state = at_seven_ropes(crew_with(CrewState(member="selma"))).model_copy(
        update={"spares": ("palm-rope", "salt-cake")}
    )
    after = exchange(state, "selma", "salt-cake")
    assert member(after, "selma").item == "salt-cake"
    assert after.spares == ("palm-rope",)


def test_a_spare_taken_puts_the_held_item_among_the_spares():
    state = at_seven_ropes().model_copy(update={"spares": ("palm-rope",)})
    after = exchange(state, "selma", "palm-rope")
    assert member(after, "selma").item == "palm-rope"
    assert after.spares == ("clay-lamp",)


def test_an_item_another_member_holds_is_swapped():
    after = exchange(at_seven_ropes(), "selma", "hem-needle")
    assert member(after, "selma").item == "hem-needle"
    assert member(after, "halima").item == "clay-lamp"


def test_an_id_both_spare_and_held_is_taken_from_the_spares():
    state = at_seven_ropes().model_copy(update={"spares": ("hem-needle",)})
    after = exchange(state, "selma", "hem-needle")
    assert member(after, "halima").item == "hem-needle"
    assert after.spares == ("clay-lamp",)


def test_putting_an_item_down_empties_the_hand_into_the_spares():
    state = at_seven_ropes()
    after = exchange(state, "selma", None)
    assert member(after, "selma").item is None
    assert after.spares == (*state.spares, "clay-lamp")


def test_an_exchange_by_a_member_who_stayed_behind_is_refused():
    state = at_seven_ropes(crew_with(CrewState(member="selma", lost_at=0)))
    assert any("selma" in p for p in refusal_of(lambda: exchange(state, "selma", None)))


def test_an_item_nowhere_to_be_had_is_refused():
    state = at_seven_ropes(crew_with(CrewState(member="halima", item="palm-rope", lost_at=0)))
    assert refusal_of(lambda: exchange(state, "selma", "palm-rope"))
    assert refusal_of(lambda: exchange(state, "selma", "no-such-item"))


def test_an_item_the_member_already_holds_is_refused():
    state = at_seven_ropes(crew_with(CrewState(member="selma")))
    assert refusal_of(lambda: exchange(state, "musa", "blue-beads"))
    assert refusal_of(lambda: exchange(state, "selma", None))


# --- after Set out -------------------------------------------------------------------------------


def test_a_night_the_crew_set_out_from_takes_no_job_and_no_ask_but_still_an_exchange():
    state = tonight(at_seven_ropes(crew_with(WOUNDED_MUSA)), waivers=1, closed=True)
    assert any("set out" in p for p in job_refusal(state, scout("halima")))
    assert any("set out" in p for p in job_refusal(state, tend("musa", "musa")))
    assert any("set out" in p for p in refusal_of(lambda: ask(state, CONTENT, "selma")))
    assert member(exchange(state, "selma", None), "selma").item is None


# --- the ended run -------------------------------------------------------------------------------


def test_an_ended_run_refuses_every_night_action():
    state = tonight(at_seven_ropes(crew_with(WOUNDED_MUSA)), waivers=1).model_copy(
        update={"ended": RunEnd(reason="too-few-walk", at=0)}
    )
    assert job_refusal(state, scout("halima"))
    assert job_refusal(state, tend("musa", "musa"))
    assert refusal_of(lambda: ask(state, CONTENT, "selma"))
    assert refusal_of(lambda: exchange(state, "selma", None))


def test_the_night_carries_the_jobs_and_the_clue_it_was_given():
    night = Night(
        jobs=(scout("halima"), tend("musa", "musa")),
        clues=(HeardClue(member="selma", clue="seven-ropes-clue-worn-lip"),),
    )
    assert night.workers == ("halima", "musa")
    assert night.asked == "selma"
    assert Night().asked is None
