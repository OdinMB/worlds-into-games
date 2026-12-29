"""What the player sees of a run: each crew member's standing, the run's phase, the rites and
customs the crew know, the resting places on the road and the one the crew stand at, what recon
revealed of the threshold ahead and of later ones, and the visits kept in the History."""

from tests.arbiter_support import make_episode
from tests.run_support import PLAIN_CREW, at_seven_ropes, set_out, shipped_content
from worlds_into_games.api.rest_views import (
    LearnEffectView,
    LearnLineView,
    ReconClueView,
    ReconEffectView,
    ReconLineView,
    ReconPartView,
    RestMarkView,
    TendedView,
    TendEffectView,
    TendLineView,
    TradeEffectView,
    TradeLineView,
)
from worlds_into_games.api.views import run_view
from worlds_into_games.content.models import (
    LearnEffect,
    Picture,
    ReconEffect,
    RestAction,
    RestEffect,
    RestingPlace,
    TendEffect,
    TradeEffect,
)
from worlds_into_games.run.state import (
    CrewState,
    FaceUp,
    KnownClue,
    LearnTaken,
    ReconTaken,
    RestStop,
    RunEnd,
    RunState,
    TendTaken,
    ThresholdRecord,
    TradeTaken,
)


def _action(action_id: str, effect: RestEffect, cost: int) -> RestAction:
    fields = {"name": f"Name of {action_id}", "description": f"About {action_id}.", "cost": cost}
    return RestAction.model_validate({"id": action_id, **fields, "effect": effect})


# One of the shipped places re-described, so each action's kind, cost and reach is stated here.
WELL = RestingPlace(
    id="kept-well",
    name="The Test Well",
    description="A well for tests.",
    picture=Picture(id="place.kept-well", description="A well for tests."),
    actions=(
        _action("test-trade", TradeEffect(gains=("palm-rope", "acacia-gum")), cost=1),
        _action("test-part", ReconEffect(reveals="part", ahead=2), cost=0),
        _action("test-clue", ReconEffect(reveals="clue", ahead=3), cost=1),
        _action("test-tend", TendEffect(scope="one"), cost=1),
        _action("test-learn", LearnEffect(teaches=("silent-hour", "no-true-names")), cost=1),
    ),
)
CONTENT = shipped_content().with_replaced([WELL])
SEVEN_ROPES = CONTENT.challenges["seven-ropes"]


def view(state: RunState, *, telling: bool = False):
    return run_view(state, CONTENT, telling=telling)


def ended(state: RunState) -> RunState:
    return state.model_copy(update={"ended": RunEnd(reason="left", at=state.position)})


def a_clue_of(state: RunState, index: int):
    """The first clue of a rolled variant of threshold `index`."""
    rolled = state.road[index].rolled
    variants = (CONTENT.variants[rolled.of(slot)] for slot in ("asks", "forbids", "third"))
    return next(variant.clues[0] for variant in variants if variant.clues)


def record(index: int, state: RunState, rest: RestStop | None) -> ThresholdRecord:
    return ThresholdRecord(
        index=index,
        challenge=state.road[index].challenge,
        rest=rest,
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


# --- the run -------------------------------------------------------------------------------------


def test_each_member_stands_lost_wounded_or_fresh_in_that_order():
    crew = (
        CrewState(member="halima", wounds=("torn-sole",), lost_at=0),
        CrewState(member="musa", wounds=("torn-sole",)),
        CrewState(member="daoud", scars=("hard-soled",)),
        CrewState(member="selma", scars=("hard-soled",)),
        PLAIN_CREW[4],
    )
    statuses = [member.status for member in view(at_seven_ropes(crew)).crew]
    assert statuses == ["lost", "wounded", "fresh", "fresh", "fresh"]


def test_the_phase_is_telling_while_told_else_ended_or_on_the_road():
    state = at_seven_ropes()
    assert view(state, telling=True).phase == "telling"
    assert view(state).phase == "road"
    assert view(ended(state)).phase == "ended"
    assert view(ended(state)).next is None


def test_the_run_shows_the_rites_and_customs_the_crew_know():
    state = at_seven_ropes().model_copy(
        update={"rites": ("salt-ring",), "customs": ("no-true-names", "bury-a-loaf")}
    )
    assert (view(state).rites, view(state).customs) == (
        ("salt-ring",),
        ("no-true-names", "bury-a-loaf"),
    )


# --- the resting places on the road --------------------------------------------------------------


def test_the_rests_on_the_road_are_marked_and_named_only_once_reached():
    state = at_seven_ropes()
    first, second = state.road[3].rest, state.road[6].rest
    assert first is not None and second is not None
    first_name = CONTENT.resting_places[first].name
    second_name = CONTENT.resting_places[second].name
    assert view(state).rests == (
        RestMarkView(index=3, name=None),
        RestMarkView(index=6, name=None),
    )

    at_first = state.model_copy(update={"position": 3, "rest": RestStop(place=first)})
    assert view(at_first).rests == (
        RestMarkView(index=3, name=first_name),
        RestMarkView(index=6, name=None),
    )
    assert second_name not in view(at_first).model_dump_json()

    crossed = state.model_copy(
        update={"position": 4, "history": (record(3, state, RestStop(place=first)),)}
    )
    assert [mark.name for mark in view(crossed).rests] == [first_name, None]


def test_a_rest_not_reached_because_the_run_ended_before_it_stays_unnamed():
    state = at_seven_ropes().model_copy(update={"position": 3})
    assert [mark.name for mark in view(ended(state)).rests] == [None, None]


# --- the resting place the crew stand at ---------------------------------------------------------


def test_the_rest_shows_its_place_and_each_action_with_its_cost_effect_and_whether_taken():
    taken = (TradeTaken(action="test-trade", paid="salt-cake"),)
    state = at_seven_ropes().model_copy(update={"rest": RestStop(place="kept-well", taken=taken)})
    rest = view(state).rest
    assert rest is not None
    assert (rest.place, rest.name, rest.picture, rest.description) == (
        "kept-well",
        "The Test Well",
        "place.kept-well",
        "A well for tests.",
    )
    assert [(a.id, a.name, a.cost, a.taken) for a in rest.actions] == [
        ("test-trade", "Name of test-trade", 1, True),
        ("test-part", "Name of test-part", 0, False),
        ("test-clue", "Name of test-clue", 1, False),
        ("test-tend", "Name of test-tend", 1, False),
        ("test-learn", "Name of test-learn", 1, False),
    ]
    assert rest.actions[0].description == "About test-trade."
    assert [a.effect for a in rest.actions] == [
        TradeEffectView(gains=("palm-rope", "acacia-gum")),
        ReconEffectView(reveals="part", ahead=2),
        ReconEffectView(reveals="clue", ahead=3),
        TendEffectView(scope="one"),
        LearnEffectView(teaches=("silent-hour", "no-true-names")),
    ]
    assert (rest.actions_left, rest.closed) == (2, False)


def test_a_closed_rest_says_so_and_none_is_shown_away_from_one_or_once_the_run_has_ended():
    state = at_seven_ropes()
    closed = state.model_copy(update={"rest": RestStop(place="kept-well", closed=True)})
    shown = view(closed).rest
    assert shown is not None and shown.closed and shown.actions_left == 3
    assert view(state).rest is None
    assert view(ended(closed)).rest is None


# --- the threshold ahead -------------------------------------------------------------------------


def test_the_threshold_ahead_carries_its_challenges_passage_for_the_wait():
    ahead = view(at_seven_ropes()).next
    assert ahead is not None
    assert ahead.challenge.wait_passage == SEVEN_ROPES.wait_passage


# --- what recon revealed -------------------------------------------------------------------------


def test_the_threshold_ahead_shows_the_parts_recon_turned_and_the_clues_heard_of_it():
    state = at_seven_ropes()
    clue = SEVEN_ROPES.forbids.variants[0].clues[0]
    state = state.model_copy(
        update={
            "face_up": (
                FaceUp(threshold=0, part="third", action="test-part"),
                FaceUp(threshold=1, part="asks", action="test-part"),
            ),
            "clues": (
                KnownClue(threshold=0, clue=clue.id, action="test-clue"),
                KnownClue(threshold=2, clue=a_clue_of(state, 2).id, action="test-clue"),
            ),
        }
    )
    ahead = view(state).next
    assert ahead is not None
    assert [(part.slot, part.label, part.facts) for part in ahead.face_up] == [
        ("third", SEVEN_ROPES.third.name, SEVEN_ROPES.third.variants[0].facts)
    ]
    assert [part.slot for part in ahead.face_down] == ["asks", "forbids"]
    assert [(c.wording, c.place) for c in ahead.clues] == [(clue.wording, "The Test Well")]


def test_ahead_holds_each_later_threshold_recon_reached_with_its_name_picture_and_finds():
    state = at_seven_ropes()
    clue = a_clue_of(state, 4)
    state = state.model_copy(
        update={
            "face_up": (
                FaceUp(threshold=0, part="asks", action="test-part"),
                FaceUp(threshold=2, part="forbids", action="test-part"),
            ),
            "clues": (KnownClue(threshold=4, clue=clue.id, action="test-clue"),),
        }
    )
    ahead = view(state).ahead
    assert [entry.index for entry in ahead] == [2, 4]
    second, fourth = (CONTENT.challenges[state.road[i].challenge] for i in (2, 4))
    assert (ahead[0].challenge, ahead[0].name, ahead[0].picture) == (
        second.id,
        second.name,
        second.picture.id,
    )
    assert [(part.slot, part.label, part.facts) for part in ahead[0].face_up] == [
        ("forbids", "What it forbids", CONTENT.variants[state.road[2].rolled.forbids].facts)
    ]
    assert ahead[0].clues == ()
    assert ahead[1].name == fourth.name and ahead[1].face_up == ()
    assert [(c.wording, c.place) for c in ahead[1].clues] == [(clue.wording, "The Test Well")]


def test_ahead_sends_nothing_of_a_later_threshold_but_its_name_picture_and_finds():
    state = at_seven_ropes().model_copy(
        update={"face_up": (FaceUp(threshold=2, part="asks", action="test-part"),)}
    )
    sent = view(state).model_dump_json()
    challenge = CONTENT.challenges[state.road[2].challenge]
    assert challenge.name in sent
    for core in (challenge.opening, challenge.stakes, challenge.wait_passage, *challenge.signs):
        assert core not in sent
    for index in (1, 3, 5, 6, 7):
        assert CONTENT.challenges[state.road[index].challenge].name not in sent


def test_ahead_leaves_out_the_thresholds_crossed_and_is_empty_once_the_run_has_ended():
    state = at_seven_ropes().model_copy(
        update={
            "position": 2,
            "face_up": (
                FaceUp(threshold=1, part="asks", action="test-part"),
                FaceUp(threshold=3, part="asks", action="test-part"),
            ),
        }
    )
    assert [entry.index for entry in view(state).ahead] == [3]
    assert view(ended(state)).ahead == ()


# --- the History ---------------------------------------------------------------------------------


def test_the_history_keeps_each_trade_tend_and_learn_taken_with_what_it_gave():
    state = at_seven_ropes()
    torn_sole = CONTENT.wound_cards["torn-sole"]
    visit = RestStop(
        place="kept-well",
        taken=(
            TradeTaken(action="test-trade", paid="salt-cake"),
            TendTaken(action="test-tend", paid="palm-rope", healed=(("musa", "torn-sole"),)),
            LearnTaken(action="test-learn", paid="acacia-gum", learned="silent-hour"),
        ),
    )
    crossed = state.model_copy(update={"position": 1, "history": (record(0, state, visit),)})
    rest = view(crossed).history[0].rest
    assert rest is not None
    assert (rest.place, rest.name) == ("kept-well", "The Test Well")
    trade, tend, learn = rest.taken
    assert isinstance(trade, TradeLineView)
    assert isinstance(tend, TendLineView)
    assert isinstance(learn, LearnLineView)
    assert (trade.kind, trade.action, trade.name, trade.paid, trade.gained) == (
        "trade",
        "test-trade",
        "Name of test-trade",
        "salt-cake",
        ("palm-rope", "acacia-gum"),
    )
    assert (tend.kind, tend.paid, tend.tended) == (
        "tend",
        "palm-rope",
        (TendedView(member="musa", wound=torn_sole.name),),
    )
    assert (learn.kind, learn.paid, learn.learned) == ("learn", "acacia-gum", "silent-hour")
    # each line carries only its own kind's field
    assert list(trade.model_dump()) == ["kind", "action", "name", "paid", "gained"]
    assert list(tend.model_dump()) == ["kind", "action", "name", "paid", "tended"]
    assert list(learn.model_dump()) == ["kind", "action", "name", "paid", "learned"]


def test_the_history_keeps_what_each_recon_turned_up_and_only_that():
    state = at_seven_ropes()
    clue = a_clue_of(state, 2)
    visit = RestStop(
        place="kept-well",
        taken=(ReconTaken(action="test-part"), ReconTaken(action="test-clue", paid="salt-cake")),
    )
    crossed = state.model_copy(
        update={
            "position": 1,
            "history": (record(0, state, visit),),
            "face_up": (
                FaceUp(threshold=0, part="forbids", action="test-part"),
                FaceUp(threshold=1, part="third", action="another-visits-recon"),
                FaceUp(threshold=2, part="asks", action="test-part"),
            ),
            "clues": (KnownClue(threshold=2, clue=clue.id, action="test-clue"),),
        }
    )
    rest = view(crossed).history[0].rest
    assert rest is not None
    by_parts, by_clue = rest.taken
    second = CONTENT.challenges[state.road[2].challenge]
    assert isinstance(by_parts, ReconLineView)
    assert isinstance(by_clue, ReconLineView)
    assert list(by_clue.model_dump()) == ["kind", "action", "name", "paid", "face_up", "clues"]
    assert by_parts.face_up == (
        ReconPartView(
            index=0,
            name=SEVEN_ROPES.name,
            slot="forbids",
            label="What it forbids",
            facts=SEVEN_ROPES.forbids.variants[0].facts,
        ),
        ReconPartView(
            index=2,
            name=second.name,
            slot="asks",
            label="What it asks",
            facts=CONTENT.variants[state.road[2].rolled.asks].facts,
        ),
    )
    assert by_parts.clues == ()
    assert by_clue.clues == (ReconClueView(index=2, name=second.name, wording=clue.wording),)
    assert by_clue.face_up == ()


def test_a_threshold_reached_without_a_rest_keeps_none_in_the_history():
    state = at_seven_ropes()
    crossed = state.model_copy(update={"position": 1, "history": (record(0, state, None),)})
    assert view(crossed).history[0].rest is None
