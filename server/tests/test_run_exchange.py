"""Exchanging items: a member takes a spare, swaps with another walking member, or puts their item
down among the spares, free at any time before the run ends and blind to resting places."""

import pytest

from narrative_rogue.run.exchange import ExchangeRefused, exchange
from narrative_rogue.run.state import CrewState, RestStop, RunEnd, RunState
from tests.run_support import PLAIN_CREW, at_seven_ropes


def crew_with(*members: CrewState) -> tuple[CrewState, ...]:
    """The plain crew with the given members in place of theirs."""
    replaced = {member.member: member for member in members}
    return tuple(replaced.get(member.member, member) for member in PLAIN_CREW)


def member(state: RunState, member_id: str) -> CrewState:
    found = state.member(member_id)
    assert found is not None
    return found


def refusal(state: RunState, member_id: str, item: str | None) -> tuple[str, ...]:
    with pytest.raises(ExchangeRefused) as caught:
        exchange(state, member_id, item)
    return caught.value.problems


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
    assert any("selma" in problem for problem in refusal(state, "selma", None))


def test_an_exchange_by_someone_not_in_the_crew_is_refused():
    assert any("tiziri" in problem for problem in refusal(at_seven_ropes(), "tiziri", None))


def test_an_item_nowhere_to_be_had_is_refused():
    state = at_seven_ropes(crew_with(CrewState(member="halima", item="palm-rope", lost_at=0)))
    assert refusal(state, "selma", "palm-rope")
    assert refusal(state, "selma", "no-such-item")


def test_an_item_the_member_already_holds_is_refused():
    state = at_seven_ropes(crew_with(CrewState(member="selma")))
    assert refusal(state, "musa", "blue-beads")
    assert refusal(state, "selma", None)


def test_an_exchange_is_free_at_a_closed_resting_place():
    state = at_seven_ropes().model_copy(
        update={"rest": RestStop(place="salt-market", closed=True)}
    )
    assert member(exchange(state, "selma", None), "selma").item is None


def test_an_ended_run_refuses_an_exchange():
    state = at_seven_ropes().model_copy(update={"ended": RunEnd(reason="too-few-walk", at=0)})
    assert refusal(state, "selma", None)
