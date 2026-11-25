"""Assembling an encounter: only the rolled truth gets in, beliefs take their truth from the roll,
the crew's state and the picture menu follow the loadout, and an inconsistent setup is refused
with every problem listed."""

from collections.abc import Callable, Iterator
from typing import Any

import pytest

from narrative_rogue.arbiter.encounter import (
    CREW_ACTOR,
    Encounter,
    EncounterSetup,
    SetupError,
    assemble_encounter,
)
from narrative_rogue.arbiter.setup import find_setup_problems, hook_subjects
from narrative_rogue.content.models import SLOT_NAMES, Hook
from tests.arbiter_support import (
    SetupData,
    assemble,
    broker_setup,
    dune_encounter,
    dune_setup,
    fixture_content,
    forward,
)

CONTENT = fixture_content()


def refusal(data: SetupData) -> SetupError:
    with pytest.raises(SetupError) as caught:
        assemble(data)
    return caught.value


def texts(value: object) -> Iterator[str]:
    """Every string anywhere in a dumped structure, keys included."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, inner in value.items():
            yield from texts(key)
            yield from texts(inner)
    elif isinstance(value, list | tuple | set | frozenset):
        for inner in value:
            yield from texts(inner)


def mentions(encounter: Encounter, text: str) -> bool:
    return any(text in found for found in texts(encounter.model_dump()))


# --- the hidden truth ----------------------------------------------------------------------------


def test_only_the_rolled_variants_reach_the_encounter() -> None:
    data = dune_setup()
    encounter = assemble(data)
    challenge = CONTENT.challenges["singing-dune"]
    rolled = set(data["rolled"].values())
    held_clues = set(data["beliefs"]["clues"])

    assert {encounter.asks.id, encounter.forbids.id, encounter.third.id} == rolled
    assert mentions(encounter, encounter.forbids.why)
    others = [
        variant
        for slot in (challenge.asks, challenge.forbids, challenge.third)
        for variant in slot.variants
        if variant.id not in rolled
    ]
    assert len(others) == 6
    for variant in others:
        assert not mentions(encounter, variant.id)
        assert not mentions(encounter, variant.facts)
        assert not mentions(encounter, variant.why)
        for clue in variant.clues:
            if clue.id not in held_clues:
                assert not mentions(encounter, clue.wording)


def test_hooks_and_rumours_not_chosen_or_held_stay_out() -> None:
    data = dune_setup()
    data["beliefs"]["rumours"] = []
    encounter = assemble(data)
    challenge = CONTENT.challenges["singing-dune"]
    assert challenge.rumours
    for rumour in challenge.rumours:
        assert not mentions(encounter, rumour.wording)
    for hook in challenge.hooks:
        if hook.id != data["hook"]:
            assert not mentions(encounter, hook.line)


def test_each_rolled_variant_takes_its_own_slot() -> None:
    encounter = dune_encounter()
    for slot in SLOT_NAMES:
        assert encounter.rolled(slot).id == dune_setup()["rolled"][slot]


# --- beliefs --------------------------------------------------------------------------------------


def test_a_belief_is_true_exactly_when_what_it_points_at_was_rolled() -> None:
    data = dune_setup()
    data["beliefs"] = {
        "clues": ["singing-dune-clue-hums-back", "singing-dune-clue-torn-sandal"],
        "rumours": ["singing-dune-rumour-shut-mouths"],
        "scouted": [],
    }
    truth = {belief.id: belief.true for belief in assemble(data).beliefs}
    assert truth == {
        "singing-dune-clue-hums-back": True,  # points at asks-a-voice, rolled
        "singing-dune-clue-torn-sandal": False,  # points at forbids-running, not rolled
        "singing-dune-rumour-shut-mouths": False,  # points at asks-silence, not rolled
    }

    data["rolled"]["asks"] = "singing-dune-asks-silence"
    truth = {belief.id: belief.true for belief in assemble(data).beliefs}
    assert truth["singing-dune-rumour-shut-mouths"] is True
    assert truth["singing-dune-clue-hums-back"] is False


def test_a_scouted_slot_is_true_and_shows_its_rolled_variant() -> None:
    data = dune_setup()
    data["beliefs"] = {"scouted": ["third", "forbids"]}
    encounter = assemble(data)
    scouted = [belief for belief in encounter.beliefs if belief.source == "scouted"]
    assert sorted(belief.slot for belief in scouted) == ["forbids", "third"]
    for belief in scouted:
        assert belief.true
        assert belief.id == encounter.rolled(belief.slot).id
        assert belief.wording == encounter.rolled(belief.slot).facts


def test_beliefs_say_which_slot_they_speak_to() -> None:
    slots = {belief.id: belief.slot for belief in dune_encounter().beliefs}
    assert slots["singing-dune-clue-torn-sandal"] == "forbids"
    assert slots["singing-dune-rumour-shut-mouths"] == "asks"


# --- the crew -------------------------------------------------------------------------------------


def test_a_weary_member_who_steps_forward_is_spent_and_one_in_the_back_row_is_not() -> None:
    encounter = dune_encounter()
    idris = encounter.member("idris")
    nadira = encounter.member("nadira")
    assert idris is not None and nadira is not None
    assert idris.weary and nadira.weary
    assert idris.spent
    assert not nadira.spent
    assert "spent" in encounter.liability_sources("idris")
    assert "spent" not in encounter.liability_sources("tariq")


def test_a_lone_member_gets_the_short_handed_note_and_a_pair_does_not() -> None:
    assert len(dune_encounter("tariq").notes) == 1
    assert dune_encounter("tariq", "idris").notes == ()


def test_forward_and_back_row_follow_the_loadout_in_its_order() -> None:
    encounter = dune_encounter("tariq", "idris")
    assert [member.id for member in encounter.forward] == ["tariq", "idris"]
    assert [member.id for member in encounter.back_row] == ["hasna", "nadira"]
    assert encounter.forward_ids == {"tariq", "idris"}


def test_liability_sources_are_a_forward_members_traits_scars_wounds_and_spent() -> None:
    encounter = dune_encounter("hasna", "idris", "tariq")
    assert encounter.liability_sources("hasna") == {
        "hasna-beast-speaker",
        "hasna-light-sleeper",
        "sand-in-the-lungs",
    }
    assert encounter.liability_sources("tariq") == {
        "tariq-true-weight",
        "tariq-quick-feet",
        "tariq-deep-in-debt",
        "rope-hard-hands",
    }
    assert encounter.liability_sources("idris") == {
        "idris-sweet-tongue",
        "idris-work-song",
        "spent",
    }
    # The back row does not act, so nothing of theirs can fire.
    assert encounter.liability_sources("nadira") == frozenset()


def test_a_liability_is_held_by_each_forward_member_who_has_it_in_forward_order() -> None:
    data = dune_setup()
    roster = {entry["member"]: entry for entry in data["roster"]}
    roster["tariq"]["wounds"] = ["sand-in-the-lungs"]
    roster["idris"]["scars"] = ["rope-hard-hands"]
    data["loadout"]["forward"] = forward("tariq", "hasna", "idris")
    encounter = assemble(data)
    assert encounter.holders_of("sand-in-the-lungs") == ("tariq", "hasna")
    assert encounter.holders_of("rope-hard-hands") == ("tariq", "idris")
    assert encounter.holders_of("idris-work-song") == ("idris",)
    # Spent is a state, not something a member has; the back row holds nothing here.
    assert encounter.holders_of("spent") == ()
    assert encounter.holders_of("nadira-light-fingers") == ()
    assert dune_encounter().holders_of("sand-in-the-lungs") == ()


def test_held_wounds_and_scars_are_kept_apart() -> None:
    encounter = dune_encounter()
    hasna = encounter.member("hasna")
    tariq = encounter.member("tariq")
    assert hasna is not None and tariq is not None
    assert hasna.wound_ids == ("sand-in-the-lungs",)
    assert hasna.scar_ids == ()
    assert tariq.wound_ids == ()
    assert tariq.scar_ids == ("rope-hard-hands",)
    assert "rope-hard-hands" in tariq.trait_ids


def test_items_committed_pieces_and_actors_follow_the_loadout() -> None:
    encounter = dune_encounter()
    assert encounter.items_of("idris") == {"blue-bead", "iron-needle"}
    assert encounter.items_of("tariq") == {"salt-cake"}
    assert encounter.items_of("nadira") == frozenset()
    assert encounter.carried_item_ids == {"blue-bead", "iron-needle", "salt-cake"}
    assert encounter.committed_piece_ids == {
        "idris",
        "tariq",
        "blue-bead",
        "iron-needle",
        "salt-cake",
        "ask-leave-at-sunset",
        "we-pour-the-first-water",
    }
    assert encounter.actor_ids == {"idris", "tariq", "singing-dune", CREW_ACTOR}


def test_without_a_rite_the_committed_pieces_have_none() -> None:
    data = dune_setup()
    data["loadout"]["rite"] = None
    data["loadout"]["customs"] = []
    encounter = assemble(data)
    assert encounter.rite is None
    assert encounter.committed_piece_ids == {
        "idris",
        "tariq",
        "blue-bead",
        "iron-needle",
        "salt-cake",
    }


# --- the consequence list -------------------------------------------------------------------------

DUNE_CORE = [
    "singing-dune-name-carried",
    "singing-dune-salt-unburied",
    "singing-dune-day-lost",
    "singing-dune-sand-swallowed",
]


def test_the_list_holds_the_core_entries_then_the_rolled_variants_own_only() -> None:
    encounter = dune_encounter()
    # Asks a voice brings its rest, forbids whistling its grave; the rolled third has none.
    assert [entry.id for entry in encounter.consequences] == [
        *DUNE_CORE,
        "singing-dune-lulled",
        "singing-dune-whistler-taken",
    ]
    assert encounter.consequence("singing-dune-lulled") == CONTENT.consequences[
        "singing-dune-lulled"
    ]
    # An entry of a variant that was not rolled is not on this encounter's list.
    assert encounter.consequence("singing-dune-runner-buried") is None

    data = dune_setup()
    data["rolled"]["asks"] = "singing-dune-asks-silence"  # no entries of its own
    data["rolled"]["forbids"] = "singing-dune-forbids-running"
    assert [entry.id for entry in assemble(data).consequences] == [
        *DUNE_CORE,
        "singing-dune-runner-buried",
    ]


def test_wound_cards_and_spoils_hold_only_what_the_lists_entries_name() -> None:
    encounter = dune_encounter()
    assert encounter.wound_cards == (CONTENT.wound_cards["sand-in-the-lungs"],)
    assert encounter.spoils == (CONTENT.items["salt-cake"],)

    # Forbids running lays the challenge's own card; the other generic cards stay out.
    data = dune_setup()
    data["rolled"]["forbids"] = "singing-dune-forbids-running"
    assert [card.id for card in assemble(data).wound_cards] == [
        "sand-in-the-lungs",
        "singing-dune-half-buried",
    ]
    # A list without an item-gained entry gives nothing.
    broker = broker_setup()
    broker["rolled"]["asks"] = "salt-pan-broker-asks-a-debt-told"
    assert assemble(broker).spoils == ()


def test_a_card_or_item_two_entries_name_is_listed_once_in_list_order() -> None:
    dune = CONTENT.challenges["singing-dune"]
    again = (
        CONTENT.consequences["singing-dune-sand-swallowed"].model_copy(
            update={"id": "singing-dune-sand-swallowed-again"}
        ),
        CONTENT.consequences["singing-dune-salt-unburied"].model_copy(
            update={"id": "singing-dune-salt-unburied-again"}
        ),
    )
    doubled = CONTENT.with_replaced(
        [dune.model_copy(update={"consequences": (*dune.consequences, *again)})]
    )
    encounter = assemble_encounter(doubled, EncounterSetup.model_validate(dune_setup()))
    assert [card.id for card in encounter.wound_cards] == ["sand-in-the-lungs"]
    assert [item.id for item in encounter.spoils] == ["salt-cake"]


# Hasna (holds sand-in-the-lungs), Idris (arrived Spent) and Tariq step forward; Nadira stays back.
TRIO = dune_encounter("hasna", "idris", "tariq")


@pytest.mark.parametrize(
    ("entry_id", "targets"),
    [
        pytest.param("singing-dune-whistler-taken", {"hasna", "idris", "tariq"}, id="lost"),
        pytest.param("singing-dune-lulled", {"idris"}, id="rest-only-on-the-spent"),
        pytest.param(
            "singing-dune-sand-swallowed", {"idris", "tariq"}, id="wound-not-on-its-cards-holder"
        ),
        pytest.param("singing-dune-name-carried", set(), id="caravan"),
        pytest.param("singing-dune-salt-unburied", set(), id="item-gained-is-the-caravans"),
    ],
)
def test_a_member_entry_falls_on_forward_members_and_a_caravan_entry_on_none(
    entry_id: str, targets: set[str]
) -> None:
    assert TRIO.targets_for(CONTENT.consequences[entry_id], frozenset()) == targets


def test_an_item_entry_falls_on_the_carried_items_not_those_spent_on_the_ask() -> None:
    data = broker_setup()
    data["loadout"]["forward"][0]["items"] = ["brass-scales", "blue-bead"]
    data["loadout"]["forward"][1]["items"] = ["salt-cake"]
    encounter = assemble(data)
    long_road = CONTENT.consequences["salt-pan-broker-long-road"]
    carried = {"brass-scales", "blue-bead", "salt-cake"}
    assert encounter.targets_for(long_road, frozenset()) == carried
    assert encounter.targets_for(long_road, frozenset({"blue-bead", "salt-cake"})) == {
        "brass-scales"
    }


def test_each_active_condition_brings_its_own_note() -> None:
    encounter = dune_encounter()
    notes = CONTENT.challenges["singing-dune"].condition_notes
    assert {(c.condition.id, c.note) for c in encounter.conditions} == {
        ("hot-wind", notes["hot-wind"]),
        ("deep-night", notes["deep-night"]),
    }


# --- the picture menu -----------------------------------------------------------------------------


def menu(encounter: Encounter) -> dict[str, str]:
    return {picture.id: picture.description for picture in encounter.pictures}


def test_the_menu_holds_the_main_plate_moods_and_the_committed_pieces_pictures() -> None:
    encounter = dune_encounter()
    moods = {mood.picture.id for mood in CONTENT.moods.values()}
    assert moods
    expected = moods | {
        "challenge.singing-dune.main",
        "vignette.singing-dune-buried-caravan",
        "crew.idris",
        "crew.tariq",
        "item.blue-bead",
        "item.iron-needle",
        "item.salt-cake",
        "rite.ask-leave-at-sunset",
        "custom.we-pour-the-first-water",
    }
    assert set(menu(encounter)) == expected
    for picture_id, description in menu(encounter).items():
        assert description == CONTENT.pictures[picture_id].description
    assert encounter.main_plate == "challenge.singing-dune.main"
    assert encounter.portrait_of("tariq") == "crew.tariq"


def test_back_row_portraits_and_uncommitted_items_are_not_on_the_menu() -> None:
    pictures = menu(dune_encounter("tariq"))
    assert "crew.tariq" in pictures
    assert "crew.idris" not in pictures
    assert "crew.hasna" not in pictures
    assert "item.blue-bead" not in pictures
    assert "item.gourd-of-water" not in pictures


def test_vignettes_come_only_with_their_rolled_variant_and_only_in_turn_three() -> None:
    encounter = dune_encounter()
    vignette = "vignette.singing-dune-buried-caravan"
    assert not encounter.picture_allowed(vignette, 1)
    assert not encounter.picture_allowed(vignette, 2)
    assert encounter.picture_allowed(vignette, 3)
    for turn in (1, 2, 3):
        assert encounter.picture_allowed("crew.idris", turn)
        assert encounter.picture_allowed("challenge.singing-dune.main", turn)
    assert not encounter.picture_allowed("crew.hasna", 1)

    data = dune_setup()
    data["rolled"]["third"] = "singing-dune-sings-for-the-wind"
    assert vignette not in menu(assemble(data))


def test_the_rite_and_customs_bring_their_pictures_only_when_committed() -> None:
    data = dune_setup()
    data["loadout"]["rite"] = None
    data["loadout"]["customs"] = ["we-eat-no-strangers-salt"]
    pictures = menu(assemble(data))
    assert not any(picture_id.startswith("rite.") for picture_id in pictures)
    assert "custom.we-eat-no-strangers-salt" in pictures
    assert "custom.we-pour-the-first-water" not in pictures


# --- hooks ----------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("hook", "subject"),
    [
        pytest.param("salt-pan-broker-knows-tariqs-debt", "tariq", id="trait"),
        pytest.param("salt-pan-broker-knows-its-scales", "nadira", id="item-carried"),
        pytest.param("salt-pan-broker-knows-nobody", None, id="nobody"),
    ],
)
def test_a_hook_whose_subject_meets_its_requirement_is_kept(hook: str, subject: str | None) -> None:
    data = broker_setup()
    data["hook"] = hook
    data["hook_subject"] = subject
    encounter = assemble(data)
    assert encounter.hook is not None
    assert encounter.hook.hook.id == hook
    assert encounter.hook.subject == subject


def test_an_encounter_may_have_no_hook() -> None:
    data = dune_setup()
    data["hook"] = None
    data["hook_subject"] = None
    assert assemble(data).hook is None


def _unhooked(data: SetupData) -> EncounterSetup:
    data["hook"] = None
    data["hook_subject"] = None
    return EncounterSetup.model_validate(data)


def test_hook_subjects_of_a_trait_hook_are_the_roster_members_with_the_trait() -> None:
    setup = _unhooked(broker_setup())
    # Tariq stays in the back row: a trait hook holds for anyone who walks with the crew.
    assert hook_subjects(CONTENT, setup, "salt-pan-broker-knows-tariqs-debt") == ("tariq",)


def test_hook_subjects_of_a_wound_hook_are_those_who_hold_the_wound_unscarred() -> None:
    setup = _unhooked(dune_setup())
    assert hook_subjects(CONTENT, setup, "singing-dune-knows-sand-in-the-lungs") == ("hasna",)


def test_hook_subjects_of_an_item_hook_are_only_the_forward_members_who_carry_it() -> None:
    data = broker_setup()
    assert hook_subjects(CONTENT, _unhooked(data), "salt-pan-broker-knows-its-scales") == (
        "nadira",
    )
    data = broker_setup()
    data["loadout"]["forward"][0]["items"] = []
    assert hook_subjects(CONTENT, _unhooked(data), "salt-pan-broker-knows-its-scales") == ()


def test_hook_subjects_of_a_scar_hook_are_every_bearer_in_roster_order() -> None:
    challenge = CONTENT.challenges["salt-pan-broker"]
    scar_hook = Hook(
        id="salt-pan-broker-knows-hard-hands",
        requirement="trait",
        required_id="rope-hard-hands",
        line="The broker knows hands that have hauled.",
    )
    content = CONTENT.with_replaced(
        [challenge.model_copy(update={"hooks": (*challenge.hooks, scar_hook)})]
    )
    data = broker_setup()
    data["roster"][3] = {"member": "tariq", "scars": ["rope-hard-hands"]}
    data["roster"][0] = {"member": "hasna", "scars": ["rope-hard-hands"]}
    assert hook_subjects(content, _unhooked(data), scar_hook.id) == ("hasna", "tariq")


def test_a_nobody_hook_has_no_subjects() -> None:
    setup = _unhooked(broker_setup())
    assert hook_subjects(CONTENT, setup, "salt-pan-broker-knows-nobody") == ()


def test_every_hook_subject_is_one_the_setup_check_accepts() -> None:
    data = broker_setup()
    setup = _unhooked(data)
    for hook in CONTENT.challenges["salt-pan-broker"].hooks:
        for subject in hook_subjects(CONTENT, setup, hook.id):
            hooked = setup.model_copy(update={"hook": hook.id, "hook_subject": subject})
            assert find_setup_problems(CONTENT, hooked) == []


# --- inconsistent setups --------------------------------------------------------------------------

Change = Callable[[SetupData], None]


def put(*keys: str | int, value: Any) -> Change:
    def change(data: SetupData) -> None:
        target: Any = data
        *parents, last = keys
        for key in parents:
            target = target[key]
        target[last] = value

    return change


def append(*keys: str | int, value: Any) -> Change:
    def change(data: SetupData) -> None:
        target: Any = data
        for key in keys:
            target = target[key]
        target.append(value)

    return change


def remove_from_roster(member: str) -> Change:
    def change(data: SetupData) -> None:
        data["roster"] = [entry for entry in data["roster"] if entry["member"] != member]

    return change


INCONSISTENT = [
    pytest.param(put("challenge", value="no-such-challenge"), "no-such-challenge", id="challenge"),
    pytest.param(put("rolled", "asks", value="no-such-variant"), "no-such-variant", id="variant"),
    pytest.param(
        put("rolled", "asks", value="singing-dune-forbids-running"),
        "singing-dune-forbids-running",
        id="variant-of-another-slot",
    ),
    pytest.param(
        put("rolled", "third", value="salt-pan-broker-holds-nothing"),
        "salt-pan-broker-holds-nothing",
        id="variant-of-another-challenge",
    ),
    pytest.param(put("conditions", value=["hot-wind", "still-air"]), "weather", id="two-weathers"),
    pytest.param(append("conditions", value="no-such-weather"), "no-such-weather", id="condition"),
    pytest.param(put("hook", value="no-such-hook"), "no-such-hook", id="hook"),
    pytest.param(
        put("hook", value="salt-pan-broker-knows-nobody"),
        "salt-pan-broker-knows-nobody",
        id="hook-of-another-challenge",
    ),
    pytest.param(put("hook_subject", value="tariq"), "tariq", id="subject-lacks-the-wound"),
    pytest.param(
        put("roster", 0, value={"member": "hasna", "scars": ["rasping-voice"]}),
        "hasna",
        id="subject-holds-only-the-wounds-scar",
    ),
    pytest.param(
        put("hook_subject", value=None),
        "singing-dune-knows-sand-in-the-lungs",
        id="hook-without-a-subject",
    ),
    pytest.param(
        put("hook", value="singing-dune-knows-nobody"),
        "singing-dune-knows-nobody",
        id="nobody-hook-with-a-subject",
    ),
    pytest.param(remove_from_roster("hasna"), "hasna", id="subject-not-in-the-roster"),
    pytest.param(
        put("loadout", "forward", value=forward("hasna", "idris", "nadira", "tariq")),
        "4",
        id="four-forward",
    ),
    pytest.param(put("loadout", "forward", value=[]), "forward", id="nobody-forward"),
    pytest.param(remove_from_roster("tariq"), "tariq", id="forward-member-not-in-the-roster"),
    pytest.param(
        put("roster", 0, "wounds", value=["sand-in-the-lungs", "owes-a-favour"]),
        "hasna",
        id="member-already-lost",
    ),
    pytest.param(
        append("loadout", "forward", value={"member": "idris", "stance": "watch", "items": []}),
        "idris",
        id="member-forward-twice",
    ),
    pytest.param(append("roster", value={"member": "nadira"}), "nadira", id="member-listed-twice"),
    pytest.param(append("roster", value={"member": "no-such-one"}), "no-such-one", id="member"),
    pytest.param(
        put("loadout", "forward", 1, "items", value=["salt-cake", "blue-bead"]),
        "blue-bead",
        id="item-committed-twice",
    ),
    pytest.param(
        append("loadout", "forward", 0, "items", value="gourd-of-water"),
        "idris",
        id="three-items-on-one-member",
    ),
    pytest.param(
        put("loadout", "forward", 1, "items", value=["no-such-item"]), "no-such-item", id="item"
    ),
    pytest.param(
        put("loadout", "forward", 0, "stance", value="no-such-pose"), "no-such-pose", id="stance"
    ),
    pytest.param(put("loadout", "rite", value="no-such-rite"), "no-such-rite", id="rite"),
    pytest.param(append("loadout", "customs", value="no-such-vow"), "no-such-vow", id="custom"),
    pytest.param(
        append("loadout", "customs", value="we-pour-the-first-water"),
        "we-pour-the-first-water",
        id="custom-sworn-twice",
    ),
    pytest.param(
        put("roster", 3, "wounds", value=["no-such-wound"]), "no-such-wound", id="wound-card"
    ),
    pytest.param(
        put("roster", 3, "scars", value=["tariq-quick-feet"]), "tariq-quick-feet", id="scar"
    ),
    pytest.param(
        append("beliefs", "clues", value="salt-pan-broker-clue-bright-pan"),
        "salt-pan-broker-clue-bright-pan",
        id="clue-of-another-challenge",
    ),
    pytest.param(
        append("beliefs", "rumours", value="no-such-rumour"), "no-such-rumour", id="rumour"
    ),
]


@pytest.mark.parametrize(("change", "named"), INCONSISTENT)
def test_an_inconsistent_setup_is_refused_naming_its_problem(change: Change, named: str) -> None:
    data = dune_setup()
    change(data)
    error = refusal(data)
    assert len(error.problems) == 1, error.problems
    assert named in error.problems[0]
    assert named in str(error)


@pytest.mark.parametrize(
    ("hook", "subject"),
    [
        pytest.param("salt-pan-broker-knows-tariqs-debt", "idris", id="trait-not-held"),
        pytest.param("salt-pan-broker-knows-its-scales", "hasna", id="item-not-carried"),
    ],
)
def test_a_hook_subject_without_what_it_requires_is_refused(hook: str, subject: str) -> None:
    data = broker_setup()
    data["hook"] = hook
    data["hook_subject"] = subject
    error = refusal(data)
    assert len(error.problems) == 1, error.problems
    assert subject in error.problems[0]


def test_several_problems_are_listed_together() -> None:
    data = dune_setup()
    data["conditions"] = ["hot-wind", "still-air"]
    data["loadout"]["forward"][1]["items"] = ["no-such-item"]
    data["roster"][0] = {"member": "hasna", "wounds": ["sand-in-the-lungs", "cracked-hands"]}
    error = refusal(data)
    assert len(error.problems) == 3
    for named in ("weather", "no-such-item", "hasna"):
        assert named in str(error)
