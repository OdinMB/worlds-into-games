"""Turning the player's Set out into the arbiter's setup for the next threshold: the run's own
rules (the rites and customs it knows among them), the roster as the run stands, what the crew
know of this threshold, and the run-tied hook chosen by the seed among those who meet one."""

import pytest

from tests.run_support import PLAIN_CREW, at_seven_ropes, set_out, shipped_content
from worlds_into_games.arbiter import assemble_encounter, find_setup_problems
from worlds_into_games.run.state import (
    CrewState,
    FaceUp,
    ForwardChoice,
    KnownClue,
    RunEnd,
    RunState,
    SetOut,
)
from worlds_into_games.run.threshold import LoadoutRefused, encounter_setup

CONTENT = shipped_content()
SEVEN_ROPES = CONTENT.challenges["seven-ropes"]
PLAIN = PLAIN_CREW


def refusal(state: RunState, chosen: SetOut) -> tuple[str, ...]:
    with pytest.raises(LoadoutRefused) as caught:
        encounter_setup(state, CONTENT, chosen)
    return caught.value.problems


Crew = tuple[CrewState, ...]


def with_member(crew: Crew, index: int, member: CrewState) -> Crew:
    return (*crew[:index], member, *crew[index + 1 :])


# --- the run's own rules -------------------------------------------------------------------------


def test_a_plain_set_out_becomes_a_setup_the_arbiter_accepts():
    state = at_seven_ropes(PLAIN)
    setup = encounter_setup(state, CONTENT, set_out("halima", "musa"))
    assert setup.challenge == SEVEN_ROPES.id
    assert setup.rolled == state.road[0].rolled
    assert [pick.items for pick in setup.loadout.forward] == [("hem-needle",), ("blue-beads",)]
    assert setup.beliefs.rumours == state.road[0].rumours
    assert find_setup_problems(CONTENT, setup) == []


def test_a_member_left_behind_carries_nothing_forward():
    setup = encounter_setup(at_seven_ropes(PLAIN), CONTENT, set_out("halima", carry=False))
    assert setup.loadout.forward[0].items == ()


def test_a_lost_member_cannot_step_forward_and_is_not_in_the_roster():
    crew = with_member(PLAIN, 0, CrewState(member="halima", lost_at=0))
    state = at_seven_ropes(crew)
    assert any("halima" in problem for problem in refusal(state, set_out("halima")))
    setup = encounter_setup(state, CONTENT, set_out("musa"))
    assert "halima" not in {entry.member for entry in setup.roster}


def test_a_member_not_in_the_crew_is_refused():
    assert any("tiziri" in p for p in refusal(at_seven_ropes(PLAIN), set_out("tiziri")))


def test_a_member_listed_twice_is_refused():
    assert any("twice" in p for p in refusal(at_seven_ropes(PLAIN), set_out("musa", "musa")))


def test_carrying_an_item_the_member_does_not_hold_is_refused():
    crew = with_member(PLAIN, 0, CrewState(member="halima"))
    problems = refusal(at_seven_ropes(crew), set_out("halima"))
    assert any("halima" in problem for problem in problems)


def test_the_same_item_carried_twice_is_refused():
    crew = with_member(PLAIN, 1, CrewState(member="musa", item="hem-needle"))
    problems = refusal(at_seven_ropes(crew), set_out("halima", "musa"))
    assert any("hem-needle" in problem for problem in problems)


def test_more_than_one_custom_is_refused():
    customs = tuple(CONTENT.customs)[:2]
    state = at_seven_ropes(PLAIN).model_copy(update={"customs": customs})
    chosen = set_out("halima").model_copy(update={"customs": customs})
    assert len(refusal(state, chosen)) == 1


def test_a_learned_rite_and_custom_go_into_the_setup():
    state = at_seven_ropes(PLAIN)
    chosen = set_out("halima").model_copy(
        update={"rite": state.rites[0], "customs": (state.customs[0],)}
    )
    setup = encounter_setup(state, CONTENT, chosen)
    assert (setup.loadout.rite, setup.loadout.customs) == (state.rites[0], (state.customs[0],))


def test_a_rite_or_custom_the_run_has_not_learned_is_refused():
    state = at_seven_ropes(PLAIN)
    rite = next(rite for rite in CONTENT.rites if rite not in state.rites)
    custom = next(custom for custom in CONTENT.customs if custom not in state.customs)
    chosen = set_out("halima").model_copy(update={"rite": rite, "customs": (custom,)})
    problems = refusal(state, chosen)
    assert any(rite in problem for problem in problems)
    assert any(custom in problem for problem in problems)


def test_an_ended_run_takes_no_set_out():
    state = at_seven_ropes(PLAIN).model_copy(update={"ended": RunEnd(reason="arrived", at=7)})
    assert refusal(state, set_out("halima"))


def test_an_id_the_content_no_longer_has_is_refused():
    crew = with_member(PLAIN, 0, CrewState(member="halima", item="vanished-item"))
    assert any("vanished-item" in p for p in refusal(at_seven_ropes(crew), set_out("halima")))


def test_the_arbiters_own_problems_join_the_refusal():
    chosen = SetOut(forward=(ForwardChoice(member="halima", stance="no-such-stance"),))
    assert any("no-such-stance" in p for p in refusal(at_seven_ropes(PLAIN), chosen))


def test_a_member_may_step_forward_without_a_stance():
    chosen = SetOut(forward=(ForwardChoice(member="halima"),))
    setup = encounter_setup(at_seven_ropes(PLAIN), CONTENT, chosen)
    assert setup.loadout.forward[0].stance is None


# --- the roster ----------------------------------------------------------------------------------


def test_the_roster_carries_each_walking_members_wounds_and_scars():
    crew = with_member(PLAIN, 2, CrewState(member="daoud", wounds=("torn-sole",), scars=()))
    setup = encounter_setup(at_seven_ropes(crew), CONTENT, set_out("halima"))
    daoud = next(entry for entry in setup.roster if entry.member == "daoud")
    assert daoud.wounds == ("torn-sole",)
    assert [entry.member for entry in setup.roster] == [member.member for member in crew]


# --- what the crew know --------------------------------------------------------------------------


def test_the_beliefs_carry_this_thresholds_clues_and_parts_face_up_and_its_rumours_only():
    clue = SEVEN_ROPES.forbids.variants[0].clues[0].id
    state = at_seven_ropes(PLAIN)
    later = CONTENT.variants[state.road[1].rolled.asks].clues[0].id
    later_clue = KnownClue(threshold=1, clue=later, action="recon")
    state = state.model_copy(
        update={
            "face_up": (
                FaceUp(threshold=0, part="third", action="recon"),
                FaceUp(threshold=1, part="forbids", action="recon"),
                FaceUp(threshold=0, part="asks", action="another-recon"),
            ),
            "clues": (later_clue, KnownClue(threshold=0, clue=clue, action="recon")),
        }
    )
    setup = encounter_setup(state, CONTENT, set_out("halima"))
    assert setup.beliefs.clues == (clue,)
    assert setup.beliefs.scouted == ("third", "asks")
    assert setup.beliefs.rumours == state.road[0].rumours

    encounter = assemble_encounter(CONTENT, setup)
    by_source = {belief.source: belief for belief in encounter.beliefs}
    assert by_source["clue"].true
    assert by_source["scouted"].true


# --- the run-tied hook ---------------------------------------------------------------------------


def test_without_anyone_meeting_a_hook_the_nobody_hook_holds():
    setup = encounter_setup(at_seven_ropes(PLAIN), CONTENT, set_out("halima"))
    assert setup.hook == "seven-ropes-knows-nobody"
    assert setup.hook_subject is None


def test_a_trait_hook_holds_for_its_bearer_even_in_the_back_row():
    crew = with_member(PLAIN, 4, CrewState(member="tiziri", item="tally-cord"))
    setup = encounter_setup(at_seven_ropes(crew), CONTENT, set_out("halima"))
    assert (setup.hook, setup.hook_subject) == ("seven-ropes-knows-tiziri", "tiziri")


def test_a_wound_hook_holds_for_the_member_holding_the_wound():
    voiceless = CrewState(member="musa", item="blue-beads", wounds=("lost-voice",))
    crew = with_member(PLAIN, 1, voiceless)
    setup = encounter_setup(at_seven_ropes(crew), CONTENT, set_out("halima"))
    assert (setup.hook, setup.hook_subject) == ("seven-ropes-knows-a-lost-voice", "musa")


def test_an_item_hook_holds_only_when_its_item_is_carried_forward():
    crew = with_member(PLAIN, 0, CrewState(member="halima", item="palm-rope"))
    carried = encounter_setup(at_seven_ropes(crew), CONTENT, set_out("halima"))
    assert (carried.hook, carried.hook_subject) == ("seven-ropes-knows-the-rope", "halima")
    left = encounter_setup(at_seven_ropes(crew), CONTENT, set_out("halima", carry=False))
    assert left.hook == "seven-ropes-knows-nobody"
    back = encounter_setup(at_seven_ropes(crew), CONTENT, set_out("musa"))
    assert back.hook == "seven-ropes-knows-nobody"


def test_with_two_members_meeting_hooks_the_seed_fixes_which_one():
    crew = with_member(
        with_member(PLAIN, 0, CrewState(member="halima", item="palm-rope")),
        4,
        CrewState(member="tiziri", item="tally-cord"),
    )
    chosen = set_out("halima")
    picks = set()
    for seed in range(30):
        state = at_seven_ropes(crew, seed=seed)
        first = encounter_setup(state, CONTENT, chosen)
        again = encounter_setup(state, CONTENT, chosen)
        assert (first.hook, first.hook_subject) == (again.hook, again.hook_subject)
        picks.add((first.hook, first.hook_subject))
    assert picks == {
        ("seven-ropes-knows-the-rope", "halima"),
        ("seven-ropes-knows-tiziri", "tiziri"),
    }
