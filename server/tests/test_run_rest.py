"""A resting place's actions: trade, recon, tend and learn, each a pure step to the next run state
or a refusal with every problem found, up to three per visit and each once."""

import pytest

from narrative_rogue.content.models import (
    SLOT_NAMES,
    LearnEffect,
    Picture,
    ReconEffect,
    RestAction,
    RestEffect,
    RestingPlace,
    SlotName,
    TendEffect,
    TradeEffect,
)
from narrative_rogue.run.rest import ACTIONS_PER_REST, RestRefused, TakeAction, take_action
from narrative_rogue.run.state import (
    CrewState,
    FaceUp,
    KnownClue,
    LearnTaken,
    ReconTaken,
    RestStop,
    RunEnd,
    RunState,
    TendTaken,
    TradeTaken,
)
from tests.run_support import PLAIN_CREW, at_seven_ropes, shipped_content


def _action(action_id: str, effect: RestEffect, cost: int = 0) -> RestAction:
    fields = {"name": "A test action", "description": "For tests.", "cost": cost}
    return RestAction.model_validate({"id": action_id, **fields, "effect": effect})


def _place(place_id: str, *actions: RestAction) -> RestingPlace:
    return RestingPlace(
        id=place_id,
        name="A test place",
        description="For tests.",
        picture=Picture(id=f"place.{place_id}", description="A test place."),
        actions=actions,
    )


# Two of the shipped places, re-described so each action's kind, cost and reach is stated here.
MARKET = _place(
    "salt-market",
    _action("test-barter", TradeEffect(gains=("palm-rope", "acacia-gum")), cost=1),
    _action("test-gift", TradeEffect(gains=("well-water-gourd",))),
    _action("test-signs", ReconEffect(reveals="part", ahead=2)),
    _action("test-gate", ReconEffect(reveals="part", ahead=1), cost=1),
    _action("test-talk", ReconEffect(reveals="clue", ahead=3)),
    _action("test-keepers", LearnEffect(teaches=("silent-hour", "no-true-names")), cost=1),
)
WELL = _place(
    "kept-well",
    _action("test-bonesetter", TendEffect(scope="one"), cost=1),
    _action("test-shade", TendEffect(scope="all")),
    _action("test-whisper", ReconEffect(reveals="clue", ahead=1)),
    _action("test-silence", ReconEffect(reveals="clue", ahead=2)),
)
CONTENT = shipped_content().with_replaced([MARKET, WELL])

# Musa holds a torn sole unscarred, Halima cracked ribs; the rest of the plain crew are whole.
WOUNDED_MUSA = CrewState(member="musa", item="blue-beads", wounds=("torn-sole",))
WOUNDED_HALIMA = CrewState(member="halima", item="hem-needle", wounds=("cracked-ribs",))
SPARES = ("salt-cake", "palm-rope", "salt-cake")


def crew_with(*members: CrewState) -> tuple[CrewState, ...]:
    """The plain crew with the given members in place of theirs."""
    replaced = {member.member: member for member in members}
    return tuple(replaced.get(member.member, member) for member in PLAIN_CREW)


def at(
    place: RestingPlace = MARKET,
    *members: CrewState,
    seed: int = 7,
    **update: object,
) -> RunState:
    """A run before the Well of Seven Ropes, standing at `place` with nothing taken yet."""
    state = at_seven_ropes(crew_with(*members), seed=seed)
    return state.model_copy(
        update={"rest": RestStop(place=place.id), "spares": SPARES, **update}
    )


def take(state: RunState, action: str, **request: str) -> RunState:
    return take_action(state, CONTENT, TakeAction.model_validate({"action": action, **request}))


def refusal(state: RunState, action: str, **request: str) -> tuple[str, ...]:
    with pytest.raises(RestRefused) as caught:
        take(state, action, **request)
    return caught.value.problems


def member(state: RunState, member_id: str) -> CrewState:
    found = state.member(member_id)
    assert found is not None
    return found


def rest(state: RunState) -> RestStop:
    assert state.rest is not None
    return state.rest


# --- trade ---------------------------------------------------------------------------------------


def test_a_paid_trade_takes_one_copy_of_the_spare_and_its_gains_join_the_spares():
    after = take(at(), "test-barter", paid="salt-cake")
    assert after.spares == ("palm-rope", "salt-cake", "palm-rope", "acacia-gum")
    assert rest(after).taken == (TradeTaken(action="test-barter", paid="salt-cake"),)


def test_a_free_trade_pays_nothing():
    after = take(at(), "test-gift")
    assert after.spares == (*SPARES, "well-water-gourd")
    assert rest(after).taken == (TradeTaken(action="test-gift"),)


# --- recon ---------------------------------------------------------------------------------------


def faces(state: RunState) -> list[tuple[int, SlotName]]:
    return [(face.threshold, face.part) for face in state.face_up]


def face_up_before(threshold: int, *parts: SlotName) -> tuple[FaceUp, ...]:
    """The given parts of a threshold, turned face-up by an earlier recon."""
    return tuple(FaceUp(threshold=threshold, part=part, action="earlier") for part in parts)


def all_face_up(threshold: int) -> tuple[FaceUp, ...]:
    return face_up_before(threshold, *SLOT_NAMES)


def rolled_clues(state: RunState, threshold: int, parts: tuple[SlotName, ...]) -> set[str]:
    rolled = state.road[threshold].rolled
    return {clue.id for part in parts for clue in CONTENT.variants[rolled.of(part)].clues}


def test_a_part_recon_turns_one_part_face_up_at_each_threshold_within_its_reach():
    state = at()
    after = take(state, "test-signs")
    assert [threshold for threshold, _ in faces(after)] == [0, 1]
    assert all(face.action == "test-signs" for face in after.face_up)
    assert rest(after).taken == (ReconTaken(action="test-signs"),)
    assert take(state, "test-signs") == after


def test_a_recon_reaches_no_further_than_the_roads_end():
    after = take(at(position=7), "test-talk")
    assert [clue.threshold for clue in after.clues] == [7]


def test_a_part_recon_skips_a_threshold_with_every_part_face_up():
    face_up = all_face_up(0)
    after = take(at(face_up=face_up), "test-signs")
    assert [face.threshold for face in after.face_up[len(face_up) :]] == [1]


def test_two_part_recons_never_turn_the_same_part():
    for seed in range(30):
        after = take(take(at(seed=seed), "test-signs"), "test-gate", paid="salt-cake")
        at_first = [part for threshold, part in faces(after) if threshold == 0]
        assert len(at_first) == 2
        assert len(set(at_first)) == 2


def test_a_clue_recon_tells_a_true_clue_of_a_face_down_part_at_each_threshold_within_reach():
    state = at(face_up=face_up_before(0, "asks", "forbids"))
    after = take(state, "test-talk")
    assert [clue.threshold for clue in after.clues] == [0, 1, 2]
    assert after.clues[0].clue in rolled_clues(state, 0, ("third",))
    for known in after.clues[1:]:
        assert known.clue in rolled_clues(state, known.threshold, SLOT_NAMES)
    assert all(known.action == "test-talk" for known in after.clues)


def test_two_clue_recons_never_tell_the_same_clue():
    for seed in range(30):
        state = at(WELL, seed=seed)
        after = take(take(state, "test-whisper"), "test-silence")
        at_first = [known.clue for known in after.clues if known.threshold == 0]
        hearable = rolled_clues(state, 0, SLOT_NAMES)
        assert len(at_first) == min(2, len(hearable))
        assert len(set(at_first)) == len(at_first)


def test_a_clue_recon_skips_a_threshold_whose_hidden_clues_are_all_heard():
    state = at(WELL, face_up=face_up_before(0, "asks", "forbids"))
    heard = tuple(
        KnownClue(threshold=0, clue=clue, action="earlier")
        for clue in sorted(rolled_clues(state, 0, ("third",)))
    )
    state = state.model_copy(update={"clues": heard})
    assert refusal(state, "test-whisper")
    after = take(state, "test-silence")
    assert [known.threshold for known in after.clues[len(heard) :]] == [1]


def test_a_recon_with_nothing_left_to_reveal_within_reach_is_refused():
    assert refusal(at(face_up=all_face_up(0)), "test-gate", paid="salt-cake")


# --- tend ----------------------------------------------------------------------------------------


def bonesetter(patient: str, wound: str, paid: str = "salt-cake") -> dict[str, str]:
    """The picks a `tend: one` reads: the spare paid, the walker and the wound."""
    return {"paid": paid, "patient": patient, "wound": wound}


def test_tending_one_turns_the_named_wound_into_its_scar():
    picks = bonesetter("musa", "torn-sole", paid="palm-rope")
    after = take(at(WELL, WOUNDED_MUSA), "test-bonesetter", **picks)
    assert member(after, "musa").wounds == ()
    assert member(after, "musa").scars == ("hard-soled",)
    assert after.spares == ("salt-cake", "salt-cake")
    assert rest(after).taken == (
        TendTaken(action="test-bonesetter", paid="palm-rope", healed=(("musa", "torn-sole"),)),
    )


def test_tending_all_scars_every_walking_members_wounds_and_no_one_elses():
    lost = CrewState(member="selma", wounds=("torn-sole",), lost_at=0)
    after = take(at(WELL, WOUNDED_MUSA, WOUNDED_HALIMA, lost), "test-shade")
    assert (member(after, "musa").wounds, member(after, "halima").wounds) == ((), ())
    assert member(after, "halima").scars == ("ribs-knit-crooked",)
    assert member(after, "selma").wounds == ("torn-sole",)
    assert rest(after).taken[0] == TendTaken(
        action="test-shade", healed=(("halima", "cracked-ribs"), ("musa", "torn-sole"))
    )


def test_tending_one_without_a_held_wound_named_is_refused():
    state = at(WELL, WOUNDED_MUSA)
    problems = refusal(state, "test-bonesetter", **bonesetter("daoud", "torn-sole"))
    assert any("daoud" in problem for problem in problems)
    assert refusal(state, "test-bonesetter", **bonesetter("musa", "cracked-ribs"))
    assert refusal(state, "test-bonesetter", paid="salt-cake")


def test_tending_one_who_stayed_behind_is_refused():
    lost = CrewState(member="musa", wounds=("torn-sole",), lost_at=0)
    problems = refusal(at(WELL, lost), "test-bonesetter", **bonesetter("musa", "torn-sole"))
    assert any("musa" in problem for problem in problems)


def test_tending_all_with_nobody_wounded_is_refused():
    assert refusal(at(WELL), "test-shade")


# --- learn ---------------------------------------------------------------------------------------


def test_learning_adds_a_rite_or_a_custom_to_what_the_run_knows():
    state = at(rites=("salt-ring",), customs=("debts-said-plain",))
    rite = take(state, "test-keepers", paid="salt-cake", learned="silent-hour")
    assert (rite.rites, rite.customs) == (("salt-ring", "silent-hour"), ("debts-said-plain",))
    assert rest(rite).taken == (
        LearnTaken(action="test-keepers", paid="salt-cake", learned="silent-hour"),
    )
    custom = take(state, "test-keepers", paid="salt-cake", learned="no-true-names")
    assert custom.customs == ("debts-said-plain", "no-true-names")
    assert custom.rites == ("salt-ring",)


def test_learning_a_piece_known_already_not_taught_here_or_unnamed_is_refused():
    state = at(rites=("silent-hour",), customs=())
    assert any(
        "silent-hour" in problem
        for problem in refusal(state, "test-keepers", paid="salt-cake", learned="silent-hour")
    )
    assert any(
        "salt-ring" in problem
        for problem in refusal(state, "test-keepers", paid="salt-cake", learned="salt-ring")
    )
    assert refusal(state, "test-keepers", paid="salt-cake")


# --- paying --------------------------------------------------------------------------------------


def test_a_spare_pays_when_no_payer_is_named_and_a_walker_carrying_the_same_keeps_it():
    state = at(MARKET, CrewState(member="halima", item="salt-cake"))
    after = take(state, "test-barter", paid="salt-cake")
    assert after.spares == ("palm-rope", "salt-cake", "palm-rope", "acacia-gum")
    assert member(after, "halima").item == "salt-cake"


def test_a_named_walkers_carried_item_pays_their_hand_empties_and_the_spares_stay():
    state = at(MARKET, CrewState(member="halima", item="salt-cake"))
    after = take(state, "test-barter", paid="salt-cake", payer="halima")
    assert member(after, "halima").item is None
    assert after.spares == (*SPARES, "palm-rope", "acacia-gum")
    assert rest(after).taken == (TradeTaken(action="test-barter", paid="salt-cake"),)


def test_the_second_of_two_carriers_pays_when_named_and_the_first_keeps_theirs():
    # Halima and Musa both carry blue beads; Halima comes first in crew order.
    state = at(MARKET, CrewState(member="halima", item="blue-beads"))
    after = take(state, "test-barter", paid="blue-beads", payer="musa")
    assert member(after, "musa").item is None
    assert member(after, "halima").item == "blue-beads"
    assert after.spares == (*SPARES, "palm-rope", "acacia-gum")


def test_a_priced_action_needs_the_item_paid_named():
    assert refusal(at(), "test-barter")
    assert refusal(at(), "test-barter", payer="halima")


def test_with_no_payer_named_the_item_paid_must_be_a_spare():
    problems = refusal(at(), "test-barter", paid="hem-needle")
    assert any("hem-needle" in problem for problem in problems)


def test_a_payer_who_does_not_carry_the_item_paid_is_refused():
    problems = refusal(at(), "test-barter", paid="hem-needle", payer="musa")
    assert any("musa" in problem for problem in problems)


def test_a_payer_who_stayed_behind_is_refused():
    lost = CrewState(member="halima", item="hem-needle", lost_at=0)
    problems = refusal(at(MARKET, lost), "test-barter", paid="hem-needle", payer="halima")
    assert any("halima" in problem for problem in problems)


def test_an_action_that_costs_nothing_takes_no_item_and_no_payer():
    assert any("salt-cake" in p for p in refusal(at(), "test-gift", paid="salt-cake"))
    assert any("halima" in p for p in refusal(at(), "test-gift", payer="halima"))


# --- the visit -----------------------------------------------------------------------------------


def test_the_actions_taken_are_kept_in_order():
    after = take(take(at(), "test-gift"), "test-signs")
    assert [taken.action for taken in rest(after).taken] == ["test-gift", "test-signs"]


def test_no_more_actions_are_taken_than_a_visit_allows():
    state = at()
    free = ["test-gift", "test-signs", "test-talk"]
    for action in free[:ACTIONS_PER_REST]:
        state = take(state, action)
    assert len(rest(state).taken) == ACTIONS_PER_REST
    assert refusal(state, "test-barter", paid="salt-cake")


def test_an_action_is_taken_once_a_visit():
    state = take(at(), "test-gift")
    assert any("test-gift" in problem for problem in refusal(state, "test-gift"))


def test_an_action_not_offered_at_this_place_is_refused():
    assert any("test-shade" in problem for problem in refusal(at(), "test-shade"))
    assert any("no-such-action" in problem for problem in refusal(at(), "no-such-action"))


def test_no_action_is_taken_away_from_a_resting_place():
    state = at().model_copy(update={"rest": None})
    assert refusal(state, "test-gift")


def test_a_visit_the_crew_set_out_from_takes_no_more_actions():
    state = at().model_copy(update={"rest": RestStop(place=MARKET.id, closed=True)})
    assert refusal(state, "test-gift")


def test_every_problem_is_found_at_once():
    state = at().model_copy(update={"rest": RestStop(place=MARKET.id, closed=True)})
    assert len(refusal(state, "test-barter")) == 2


def test_an_ended_run_takes_no_action():
    state = at(ended=RunEnd(reason="left", at=0))
    assert refusal(state, "test-gift")
