"""What the player sees of a run: each crew member's standing and the run's phase."""

from narrative_rogue.api.views import run_view
from narrative_rogue.run.state import CrewState, RunEnd
from tests.run_support import PLAIN_CREW, at_seven_ropes, shipped_content

CONTENT = shipped_content()


def test_each_member_stands_lost_wounded_weary_or_fresh_in_that_order():
    crew = (
        CrewState(member="halima", wounds=("torn-sole",), weary=True, lost_at=0),
        CrewState(member="musa", wounds=("torn-sole",), weary=True),
        CrewState(member="daoud", scars=("hard-soled",), weary=True),
        CrewState(member="selma", scars=("hard-soled",)),
        PLAIN_CREW[4],
    )
    view = run_view(at_seven_ropes(crew), CONTENT, telling=False)
    assert [member.status for member in view.crew] == [
        "lost",
        "wounded",
        "weary",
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
