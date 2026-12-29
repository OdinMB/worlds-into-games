"""A run rolled on content that has since lost some of its ids: which of the ids it still stands
on the loaded content lacks."""

from collections.abc import Callable

import pytest

from tests.run_support import rolled, shipped_content
from worlds_into_games.run.stale import missing_ids
from worlds_into_games.run.state import KnownClue, RestStop, RunState

CONTENT = shipped_content()
GONE = "gone-from-the-content"


def _with_threshold(state: RunState, index: int, **update: object) -> RunState:
    road = list(state.road)
    road[index] = road[index].model_copy(update=update)
    return state.model_copy(update={"road": tuple(road)})


def _with_member(state: RunState, **update: object) -> RunState:
    first, *rest = state.crew
    return state.model_copy(update={"crew": (first.model_copy(update=update), *rest)})


def _later_variant(state: RunState) -> RunState:
    rolled_parts = state.road[5].rolled.model_copy(update={"forbids": GONE})
    return _with_threshold(state, 5, rolled=rolled_parts)


def test_a_run_rolled_on_the_loaded_content_names_nothing_missing():
    assert missing_ids(rolled(), CONTENT) == ()


def test_the_next_thresholds_lost_challenge_and_condition_are_both_named():
    state = _with_threshold(
        rolled(), 0, challenge="retired-challenge", conditions=("retired-condition",)
    )
    assert missing_ids(state, CONTENT) == ("retired-challenge", "retired-condition")


@pytest.mark.parametrize(
    "lose",
    [
        pytest.param(lambda s: _with_threshold(s, 4, challenge=GONE), id="a later challenge"),
        pytest.param(_later_variant, id="a later rolled part"),
        pytest.param(lambda s: _with_threshold(s, 0, rumours=(GONE,)), id="a rumour"),
        pytest.param(lambda s: _with_threshold(s, 3, rest=GONE), id="a resting place ahead"),
        pytest.param(lambda s: s.model_copy(update={"rest": RestStop(place=GONE)}), id="the visit"),
        pytest.param(lambda s: _with_member(s, member=GONE), id="a crew member"),
        pytest.param(lambda s: _with_member(s, item=GONE), id="a held item"),
        pytest.param(lambda s: _with_member(s, wounds=(GONE,)), id="a wound"),
        pytest.param(lambda s: _with_member(s, scars=(GONE,)), id="a scar"),
        pytest.param(lambda s: s.model_copy(update={"spares": (GONE,)}), id="a spare"),
        pytest.param(lambda s: s.model_copy(update={"rites": (GONE,)}), id="a rite"),
        pytest.param(lambda s: s.model_copy(update={"customs": (GONE,)}), id="a custom"),
        pytest.param(
            lambda s: s.model_copy(
                update={"clues": (KnownClue(threshold=2, clue=GONE, action="test-recon"),)}
            ),
            id="a clue heard",
        ),
    ],
)
def test_each_id_the_run_stands_on_is_checked(lose: Callable[[RunState], RunState]):
    assert missing_ids(lose(rolled()), CONTENT) == (GONE,)


def test_an_id_named_twice_is_named_once():
    state = rolled().model_copy(update={"spares": (GONE, GONE), "customs": (GONE,)})
    assert missing_ids(state, CONTENT) == (GONE,)


def test_a_crossed_threshold_is_not_checked_since_the_history_reads_it_by_name():
    state = _with_threshold(rolled(), 0, challenge=GONE).model_copy(update={"position": 1})
    assert missing_ids(state, CONTENT) == ()


def test_a_clue_heard_about_a_crossed_threshold_is_not_checked():
    clue = KnownClue(threshold=0, clue=GONE, action="test-recon")
    state = rolled().model_copy(update={"position": 1, "clues": (clue,)})
    assert missing_ids(state, CONTENT) == ()
