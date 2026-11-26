"""Making a parsed episode legal for its encounter: invented references are dropped or cleared,
invalid fired costs and consequence picks removed, bad pictures fall back, the shape is trimmed,
the consequence rules clamp last, and the two unrepairable shapes are rejected. Every change is
one correction."""

from typing import Any

import pytest

from narrative_rogue.arbiter.consequences import clamp_judgement
from narrative_rogue.arbiter.corrections import Correction
from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.enforce import EpisodeRejected, enforce, enforce_judgement
from narrative_rogue.arbiter.episode import Beat, Episode
from tests.arbiter_support import (
    EpisodeData,
    assemble,
    beat,
    broker_setup,
    dune_encounter,
    dune_setup,
    episode_data,
    forward,
    judged,
    liability,
    make_episode,
    staged_for,
)

# Idris (weary, so Spent; carries the blue bead and the iron needle) and Tariq (carries the salt
# cake; carries the scar rope-hard-hands). The rite is ask-leave-at-sunset and the custom
# we-pour-the-first-water. Hasna and Nadira stay in the back row. The third rolled variant has a
# vignette, allowed in turn 3 only. The list: the dune's core entries (among them a bad wound
# laying sand-in-the-lungs, and day-lost on the caravan), the rest `lulled` from the asks, and
# the grave `whistler-taken` from the forbids.
PAIR = dune_encounter()
# Nadira (carries the brass scales) and Hasna (carries nothing); the broker's core list has an
# item-lost, `long-road`.
BROKER = assemble(broker_setup())

LULLED = "singing-dune-lulled"
SWALLOWED = "singing-dune-sand-swallowed"
DAY_LOST = "singing-dune-day-lost"

MAIN = "challenge.singing-dune.main"
VIGNETTE = "vignette.singing-dune-buried-caravan"
IDRIS = "crew.idris"
TARIQ = "crew.tariq"


def found(corrections: tuple[Correction, ...]) -> list[tuple[str, str]]:
    """The corrections as sorted (kind, where) pairs: a change recorded twice shows up twice."""
    return sorted((correction.kind, correction.where) for correction in corrections)


def enforced(
    data: EpisodeData, encounter: Encounter = PAIR
) -> tuple[Episode, list[tuple[str, str]]]:
    result = enforce(Episode.model_validate(data), encounter)
    return result.episode, found(result.corrections)


def first_beat(episode: Episode) -> Beat:
    return episode.turns[0].beats[0]


def with_beats(*beats: dict[str, Any], turn: int = 0) -> EpisodeData:
    data = episode_data()
    data["turns"][turn]["beats"] = list(beats)
    return data


def a_beat(actor: str = "idris", **fields: Any) -> dict[str, Any]:
    return {**beat(actor), **fields}


def test_a_legal_episode_comes_back_unchanged() -> None:
    data = with_beats(
        a_beat("singing-dune", target="idris"),
        a_beat(
            "idris",
            item="blue-bead",
            target="salt-cake",
            lights=["idris", "blue-bead", "ask-leave-at-sunset", "we-pour-the-first-water"],
            pictures=[IDRIS, "item.blue-bead"],
            close_up="blue-bead",
        ),
        a_beat(
            "crew",
            lights=["we-pour-the-first-water"],
            pictures=["custom.we-pour-the-first-water"],
        ),
    )
    data["turns"][2]["beats"] = [a_beat("tariq", pictures=[TARIQ, VIGNETTE])]
    data["judgement"]["turns"] = [
        judged(LULLED, "idris", fired=[liability("idris", "spent", crosses_forbids=False)]),
        judged(DAY_LOST, acted=["tariq", "salt-cake"]),
        judged(SWALLOWED, "tariq", acted=["tariq", "we-pour-the-first-water"]),
    ]
    episode = Episode.model_validate(data)
    result = enforce(episode, PAIR)
    assert result.episode == episode
    assert result.corrections == ()


# --- invented references --------------------------------------------------------------------------


def test_a_beat_whose_actor_is_not_in_the_encounter_is_dropped() -> None:
    data = with_beats(
        a_beat("idris"),
        a_beat("hasna"),  # in the back row
        a_beat("singing-dune"),
        a_beat("a-stranger"),
        a_beat("crew"),
    )
    episode, corrections = enforced(data)
    assert [b.actor for b in episode.turns[0].beats] == ["idris", "singing-dune", "crew"]
    assert corrections == [
        ("invented_reference", "turns[0].beats[1]"),
        ("invented_reference", "turns[0].beats[3]"),
    ]


@pytest.mark.parametrize(
    ("field", "bad", "good"),
    [
        pytest.param("item", "gourd-of-water", "iron-needle", id="item-nobody-forward-carries"),
        pytest.param("item", "item.gourd-of-water", "iron-needle", id="item-uncarried-as-picture"),
        pytest.param("target", "nadira", "singing-dune", id="target-in-the-back-row"),
        pytest.param("target", "crew.nadira", "singing-dune", id="target-back-row-portrait"),
        pytest.param(
            "target", "rite.salt-circle", "ask-leave-at-sunset", id="target-uncommitted-rite"
        ),
        pytest.param("target", "a-stranger", "salt-cake", id="target-invented"),
        pytest.param("target", "gourd-of-water", "ask-leave-at-sunset", id="target-the-rite"),
        pytest.param(
            "target", "an-old-custom", "we-pour-the-first-water", id="target-a-custom"
        ),
        pytest.param("close_up", "gourd-of-water", "salt-cake", id="close-up-not-committed"),
        pytest.param("close_up", "idris", "blue-bead", id="close-up-not-an-item"),
    ],
)
def test_an_invented_beat_reference_is_cleared_and_a_valid_one_kept(
    field: str, bad: str, good: str
) -> None:
    episode, corrections = enforced(with_beats(a_beat(**{field: bad}), a_beat(**{field: good})))
    beats = episode.turns[0].beats
    assert getattr(beats[0], field) is None
    assert getattr(beats[1], field) == good
    assert corrections == [("invented_reference", f"turns[0].beats[0].{field}")]


@pytest.mark.parametrize(
    ("actor", "field", "misplaced"),
    [
        # The 2026-11-24 23:28 run: Zaid using the palm rope Daoud carries (line 148).
        pytest.param("idris", "item", "salt-cake", id="item-in-another-members-hands"),
        # The same run's lines 55 and 178: the item the stranger takes, put in its item field.
        pytest.param("singing-dune", "item", "blue-bead", id="carried-item-the-challenge-holds"),
        pytest.param("idris", "item", "item.iron-needle", id="own-item-as-its-picture"),
        pytest.param("idris", "item", "idris-iron-needle", id="own-item-with-member-prefix"),
        pytest.param("idris", "target", "item.salt-cake", id="target-a-carried-item-as-picture"),
        pytest.param("idris", "target", "rite.ask-leave-at-sunset", id="target-rite-as-picture"),
        pytest.param("idris", "target", "crew.tariq", id="target-a-forward-portrait"),
        pytest.param("idris", "close_up", "item.blue-bead", id="close-up-as-picture"),
    ],
)
def test_a_real_id_in_the_wrong_hands_form_or_field_is_cleared_as_misplaced(
    actor: str, field: str, misplaced: str
) -> None:
    # Cleared as before, but a real id the encounter holds, not an invention: gate 5 does not
    # count it.
    episode, corrections = enforced(with_beats(a_beat(actor, **{field: misplaced})))
    assert getattr(first_beat(episode), field) is None
    assert corrections == [("misplaced_id", f"turns[0].beats[0].{field}")]


@pytest.mark.parametrize(
    ("actor", "misplaced"),
    [
        # The 23:28 run's line 96: a custom acting a beat, which acts through `crew`.
        pytest.param("we-pour-the-first-water", True, id="the-committed-custom"),
        pytest.param("ask-leave-at-sunset", True, id="the-committed-rite"),
        pytest.param("rite.ask-leave-at-sunset", True, id="the-rite-as-its-picture"),
        pytest.param("blue-bead", True, id="a-carried-item"),
        pytest.param("crew.idris", True, id="a-forward-members-portrait"),
        pytest.param("we-eat-no-strangers-salt", False, id="a-custom-not-sworn"),
        pytest.param("salt-circle", False, id="a-rite-not-performed"),
        pytest.param("crew.nadira", False, id="a-back-row-portrait"),
    ],
)
def test_a_committed_piece_acting_a_beat_is_dropped_as_misplaced_and_anything_else_invented(
    actor: str, misplaced: bool
) -> None:
    episode, corrections = enforced(with_beats(a_beat("idris"), a_beat(actor)))
    assert [b.actor for b in episode.turns[0].beats] == ["idris"]
    kind = "misplaced_id" if misplaced else "invented_reference"
    assert corrections == [(kind, "turns[0].beats[1]")]


@pytest.mark.parametrize(
    ("actor", "action"),
    [
        # The 23:28 run's lines 1, 11 and 97: Daoud laying a knife nobody carries.
        pytest.param("idris", "lays his knife against the stake", id="a-knife-nobody-carries"),
        pytest.param("idris", "reaches for his salt-cutter's knife", id="a-knife-after-a-word"),
        pytest.param("tariq", "draws his own blade", id="a-blade-nobody-carries"),
        pytest.param("tariq", "coils his rope at the crest", id="a-rope-nobody-carries"),
        pytest.param("crew", "lay their knives down", id="the-crew-and-a-plural"),
        pytest.param("idris", "draws his salt-knife", id="a-hyphenated-knife"),
    ],
)
def test_a_beat_whose_action_gives_its_actor_a_thing_the_scene_lacks_is_dropped_as_invented(
    actor: str, action: str
) -> None:
    result = enforce(
        Episode.model_validate(with_beats(a_beat("idris"), a_beat(actor, action=action))), PAIR
    )
    assert [b.actor for b in result.episode.turns[0].beats] == ["idris"]
    assert found(result.corrections) == [("invented_reference", "turns[0].beats[1]")]
    # A beat is story: dropping it changes no gain or loss.
    assert [c.moved_outcome for c in result.corrections] == [False]


@pytest.mark.parametrize(
    ("actor", "action"),
    [
        pytest.param("idris", "threads his needle", id="one-the-actor-carries"),
        pytest.param("idris", "lifts his beads to the light", id="a-plural-the-actor-carries"),
        pytest.param("tariq", "threads his needle", id="one-another-forward-member-carries"),
        pytest.param("tariq", "breaks his cake of salt", id="one-the-actor-carries-too"),
        pytest.param("idris", "lays his hand on the knife", id="a-thing-not-called-the-actors"),
        pytest.param("idris", "draws his breath", id="no-carried-thing"),
        # A comma or a dash ends the phrase, and a hyphenated word names its last part.
        pytest.param("tariq", "sets his feet, rope over the lip", id="a-comma-ends-the-phrase"),
        pytest.param("tariq", "sets his feet — rope in hand", id="a-dash-ends-the-phrase"),
        pytest.param("tariq", "spreads his rope-burned palms", id="a-hyphenated-modifier"),
        pytest.param("idris", "turns her lamp-lit face", id="another-hyphenated-modifier"),
        pytest.param("singing-dune", "bares its blade of sand", id="the-challenges-own"),
    ],
)
def test_a_beat_whose_action_names_a_thing_the_scene_holds_is_kept(actor: str, action: str) -> None:
    episode, corrections = enforced(with_beats(a_beat(actor, action=action)))
    assert first_beat(episode).action == action
    assert corrections == []


def test_a_thing_an_entry_on_the_list_gives_is_in_the_scene() -> None:
    # The dune's core list gives a salt cake, which nobody forward carries here.
    alone = dune_encounter("idris")
    data = staged_for(episode_data(), alone)
    action = "pockets his cake of salt"
    data["turns"][2]["beats"] = [a_beat("idris", action=action, pictures=[MAIN])]
    episode, corrections = enforced(data, alone)
    assert episode.turns[2].beats[0].action == action
    assert corrections == []


@pytest.mark.parametrize(
    ("named", "misplaced"),
    [
        # The 23:28 run's line 97: the rite named by its picture's id.
        pytest.param("rite.ask-leave-at-sunset", True, id="the-rite-as-its-picture"),
        pytest.param("custom.we-pour-the-first-water", True, id="the-custom-as-its-picture"),
        pytest.param("item.salt-cake", True, id="a-carried-item-as-its-picture"),
        pytest.param("crew.idris", True, id="a-forward-members-portrait"),
        # The 23:28 run's line 107: `daoud-iron-spade` for the spade Daoud carries.
        pytest.param("tariq-salt-cake", True, id="an-item-with-its-carriers-id"),
        pytest.param("rite.salt-circle", False, id="a-rite-not-performed-as-picture"),
        pytest.param("item.gourd-of-water", False, id="an-uncarried-item-as-picture"),
        pytest.param("crew.nadira", False, id="a-back-row-portrait"),
        pytest.param("idris-salt-cake", False, id="an-item-with-another-members-id"),
        pytest.param("tariq-gourd-of-water", False, id="an-uncarried-item-with-a-members-id"),
    ],
)
def test_a_real_piece_in_the_wrong_form_named_as_a_piece_is_dropped_as_misplaced(
    named: str, misplaced: bool
) -> None:
    episode, corrections = enforced(named_as_a_piece(named))
    assert as_pieces(episode) == ([], (), ())
    kind = "misplaced_id" if misplaced else "invented_reference"
    assert corrections == [(kind, where) for where in AS_A_PIECE]


@pytest.mark.parametrize(
    ("named", "member"),
    [
        pytest.param("tariq-quick-feet", "tariq", id="a-trait"),
        pytest.param("rope-hard-hands", "tariq", id="a-scar"),
        pytest.param("quick-feet", "tariq", id="a-trait-without-its-member"),
        pytest.param("idris-work", "idris", id="a-trait-cut-short"),
    ],
)
def test_a_forward_members_own_liability_as_a_beat_target_is_that_member(
    named: str, member: str
) -> None:
    # A misfiled real id, as the 17:01 luna-low run's `halima-camel-tongue` target: repaired
    # like the other misplaced ids, which gate 5 does not count.
    episode, corrections = enforced(with_beats(a_beat("singing-dune", target=named)))
    assert first_beat(episode).target == member
    assert corrections == [("misplaced_id", "turns[0].beats[0].target")]


def a_cost_fired(member: str, source: str) -> dict[str, Any]:
    return judged(fired=[liability(member, source, crosses_forbids=False)])


@pytest.mark.parametrize(
    ("turns", "kept"),
    [
        # Tariq's cost fired on the beat's turn: his hand may take Idris's bead, as the 17:01
        # run's Strong Back took the cake from Selma's hands.
        pytest.param([a_cost_fired("tariq", "tariq-quick-feet"), judged(), judged()], True,
                     id="cost-fired-that-turn"),
        pytest.param([judged(), a_cost_fired("tariq", "tariq-quick-feet"), judged()], False,
                     id="cost-fired-another-turn"),
        pytest.param([a_cost_fired("idris", "idris-work-song"), judged(), judged()], False,
                     id="someone-elses-cost"),
    ],
)
def test_a_member_whose_cost_fired_that_turn_may_handle_another_forward_members_item(
    turns: list[dict[str, Any]], kept: bool
) -> None:
    data = with_beats(a_beat("tariq", item="blue-bead"))  # Idris carries it
    data["judgement"]["turns"] = turns
    episode, corrections = enforced(data)
    assert first_beat(episode).item == ("blue-bead" if kept else None)
    # Out of his hands it is cleared, but it is a real item in the wrong hands, no invention.
    assert corrections == ([] if kept else [("misplaced_id", "turns[0].beats[0].item")])


def test_a_fired_cost_never_brings_an_item_nobody_forward_carries_and_spent_takes_nothing() -> None:
    data = with_beats(a_beat("tariq", item="gourd-of-water"), a_beat("idris", item="salt-cake"))
    data["judgement"]["turns"][0] = judged(
        fired=[
            liability("tariq", "tariq-quick-feet", crosses_forbids=False),
            liability("idris", "spent", crosses_forbids=False),
        ]
    )
    episode, corrections = enforced(data)
    assert [b.item for b in episode.turns[0].beats] == [None, None]
    assert corrections == [
        ("invented_reference", "turns[0].beats[0].item"),
        # Tariq carries the cake: in Spent Idris's hands it is misplaced, not invented.
        ("misplaced_id", "turns[0].beats[1].item"),
    ]


def test_the_crew_may_use_any_carried_item_and_the_challenge_none() -> None:
    episode, corrections = enforced(
        with_beats(
            a_beat("crew", item="salt-cake"),  # Tariq carries it
            a_beat("crew", item="iron-needle"),  # Idris carries it
            a_beat("crew", item="gourd-of-water"),  # nobody carries it
            a_beat("singing-dune", item="blue-bead"),
        )
    )
    assert [b.item for b in episode.turns[0].beats] == ["salt-cake", "iron-needle", None, None]
    assert corrections == [
        ("invented_reference", "turns[0].beats[2].item"),
        # A carried item in the challenge's hands is a real one in the wrong field.
        ("misplaced_id", "turns[0].beats[3].item"),
    ]


def test_only_committed_pieces_stay_lit() -> None:
    lights = [
        "idris",
        "nadira",  # back row
        "salt-cake",
        "gourd-of-water",  # not carried
        "ask-leave-at-sunset",
        "singing-dune",  # the challenge is not a committed piece
        "we-pour-the-first-water",
    ]
    episode, corrections = enforced(with_beats(a_beat(lights=lights)))
    assert first_beat(episode).lights == (
        "idris",
        "salt-cake",
        "ask-leave-at-sunset",
        "we-pour-the-first-water",
    )
    assert corrections == [
        ("invented_reference", "turns[0].beats[0].lights[1]"),
        ("invented_reference", "turns[0].beats[0].lights[3]"),
        ("misplaced_id", "turns[0].beats[0].lights[5]"),
    ]


def with_pieces(*pieces: tuple[str, str]) -> EpisodeData:
    """An episode whose judgement assesses the given (piece, effect) pairs, in order."""
    data = episode_data()
    data["judgement"]["pieces"] = [
        {"piece": piece, "effect": effect, "reason": f"{piece} mattered."}
        for piece, effect in pieces
    ]
    return data


def assessed(episode: Episode) -> list[tuple[str, str]]:
    return [(p.piece, p.effect.value) for p in episode.judgement.pieces]


def test_a_piece_assessment_of_an_uncommitted_piece_is_dropped() -> None:
    pieces = ["blue-bead", "nadira", "tariq", "gourd-of-water", "singing-dune", "rope-hard-hands"]
    episode, corrections = enforced(with_pieces(*((piece, "helps") for piece in pieces)))
    assert [p.piece for p in episode.judgement.pieces] == ["blue-bead", "tariq"]
    assert corrections == [
        ("invented_reference", "judgement.pieces[1]"),
        ("invented_reference", "judgement.pieces[3]"),
        # Tariq's own scar, credited to Tariq, who is assessed already: merged into his entry.
        ("liability_merged", "judgement.pieces[5]"),
        # The challenge is an actor, not a committed piece.
        ("misplaced_id", "judgement.pieces[4]"),
    ]


# --- a member's own trait, scar or wound named as a piece -----------------------------------------

# Hasna steps forward holding her wound, beside Idris (Spent); Tariq, with his scar, and Nadira
# stay in the back row.
HASNA_AND_IDRIS = dune_encounter("hasna", "idris")


def test_a_forward_members_own_trait_or_wound_in_the_judgement_is_credited_to_them() -> None:
    episode, corrections = enforced(
        with_pieces(
            ("idris-work-song", "backfires"),  # a trait
            ("sand-in-the-lungs", "hinders"),  # a wound card Hasna holds
            ("tariq-quick-feet", "helps"),  # a back-row member's trait
            ("rope-hard-hands", "helps"),  # a back-row member's scar
            ("spent", "hinders"),  # Idris arrived Spent, and is assessed already
        ),
        HASNA_AND_IDRIS,
    )
    assert assessed(episode) == [("idris", "backfires"), ("hasna", "hinders")]
    assert corrections == [
        ("invented_reference", "judgement.pieces[2]"),
        ("invented_reference", "judgement.pieces[3]"),
        ("liability_as_piece", "judgement.pieces[0]"),
        ("liability_as_piece", "judgement.pieces[1]"),
        ("liability_merged", "judgement.pieces[4]"),
    ]


def test_a_forward_members_own_trait_or_wound_lit_on_a_beat_is_credited_to_them() -> None:
    lights = ["idris-sweet-tongue", "sand-in-the-lungs", "rope-hard-hands", "spent", "blue-bead"]
    episode, corrections = enforced(with_beats(a_beat(lights=lights)), HASNA_AND_IDRIS)
    assert first_beat(episode).lights == ("idris", "hasna", "blue-bead")
    assert corrections == [
        ("invented_reference", "turns[0].beats[0].lights[2]"),
        ("liability_as_piece", "turns[0].beats[0].lights[0]"),
        ("liability_as_piece", "turns[0].beats[0].lights[1]"),
        # Spent, Idris's, who is lit already.
        ("liability_merged", "turns[0].beats[0].lights[3]"),
    ]


def test_a_wound_two_forward_members_hold_names_no_one_and_is_dropped() -> None:
    data = dune_setup()
    roster = {entry["member"]: entry for entry in data["roster"]}
    roster["idris"]["wounds"] = ["sand-in-the-lungs"]
    data["loadout"]["forward"] = forward("hasna", "idris")
    both = assemble(data)
    named = with_pieces(("sand-in-the-lungs", "hinders"), ("hasna", "helps"))
    named["turns"][0]["beats"][0]["lights"] = ["sand-in-the-lungs", "hasna"]
    episode, corrections = enforced(named, both)
    assert assessed(episode) == [("hasna", "helps")]
    assert first_beat(episode).lights == ("hasna",)
    assert corrections == [
        ("liability_as_piece", "judgement.pieces[0]"),
        ("liability_as_piece", "turns[0].beats[0].lights[0]"),
    ]


# --- real ids in the wrong place ------------------------------------------------------------------


def named_as_a_piece(named: str, encounter: Encounter = PAIR) -> EpisodeData:
    """An episode on `encounter` naming `named` as its one assessed piece, as what acts in turn 2
    and as what the first page lights, and nothing else that could need repair."""
    data = staged_for(episode_data(), encounter)
    data["judgement"]["pieces"] = [{"piece": named, "effect": "hinders", "reason": "It mattered."}]
    data["judgement"]["turns"][1]["acted"] = [named]
    data["turns"][0]["beats"][0]["lights"] = [named]
    return data


# Where `named_as_a_piece` names its id.
AS_A_PIECE = ["judgement.pieces[0]", "judgement.turns[1].acted[0]", "turns[0].beats[0].lights[0]"]


def as_pieces(episode: Episode) -> tuple[list[str], tuple[str, ...], tuple[str, ...]]:
    """What the episode keeps where `named_as_a_piece` named its id."""
    pieces = [piece for piece, _ in assessed(episode)]
    return pieces, episode.judgement.turns[1].acted, first_beat(episode).lights


@pytest.mark.parametrize(
    "named",
    ["singing-dune", "crew", "challenge.singing-dune", "challenge.singing-dune.main"],
)
def test_the_challenge_or_the_crew_named_as_a_piece_is_dropped_as_misplaced(named: str) -> None:
    episode, corrections = enforced(named_as_a_piece(named))
    assert as_pieces(episode) == ([], (), ())
    assert corrections == [("misplaced_id", where) for where in AS_A_PIECE]


@pytest.mark.parametrize("named", ["challenge.singing-dune", "challenge.singing-dune.main"])
def test_the_challenge_in_picture_form_as_a_beats_actor_or_target_becomes_its_id(
    named: str,
) -> None:
    episode, corrections = enforced(with_beats(a_beat(named), a_beat("idris", target=named)))
    first, second = episode.turns[0].beats
    assert (first.actor, second.target) == ("singing-dune", "singing-dune")
    assert corrections == [
        ("misplaced_id", "turns[0].beats[0].actor"),
        ("misplaced_id", "turns[0].beats[1].target"),
    ]


def test_spent_named_as_a_piece_is_credited_to_the_one_member_who_arrived_spent() -> None:
    # Idris arrived Spent; Tariq did not.
    episode, corrections = enforced(named_as_a_piece("spent"))
    assert as_pieces(episode) == (["idris"], ("idris",), ("idris",))
    assert corrections == [("liability_as_piece", where) for where in AS_A_PIECE]


def test_spent_named_as_a_piece_is_dropped_when_two_members_arrived_spent() -> None:
    encounter = dune_encounter("idris", "nadira")
    episode, corrections = enforced(named_as_a_piece("spent", encounter), encounter)
    assert as_pieces(episode) == ([], (), ())
    assert corrections == [("liability_as_piece", where) for where in AS_A_PIECE]


def test_spent_named_as_a_piece_when_nobody_arrived_spent_is_an_invention() -> None:
    # Gate 5 counts it, as it counts `spent` fired for a member who did not arrive Spent.
    encounter = dune_encounter("tariq")
    episode, corrections = enforced(named_as_a_piece("spent", encounter), encounter)
    assert as_pieces(episode) == ([], (), ())
    assert corrections == [("invented_reference", where) for where in AS_A_PIECE]


@pytest.mark.parametrize(
    ("encounter", "named", "member"),
    [
        pytest.param(PAIR, "work-song", "idris", id="trait-without-its-members-id"),
        pytest.param(PAIR, "idris-work", "idris", id="trait-cut-short"),
        pytest.param(PAIR, "rope-hard", "tariq", id="scar-cut-short"),
        pytest.param(HASNA_AND_IDRIS, "sand-in-the", "hasna", id="held-wound-cut-short"),
    ],
)
def test_a_shortened_trait_scar_or_wound_named_as_a_piece_is_credited_to_its_member(
    encounter: Encounter, named: str, member: str
) -> None:
    episode, corrections = enforced(named_as_a_piece(named, encounter), encounter)
    assert as_pieces(episode) == ([member], (member,), (member,))
    assert corrections == [("liability_as_piece", where) for where in AS_A_PIECE]


@pytest.mark.parametrize(("source", "real"), [("work-song", "idris-work-song"),
                                             ("idris-work", "idris-work-song")])
def test_a_fired_cost_whose_source_shortens_its_members_own_is_given_the_real_one(
    source: str, real: str
) -> None:
    fired = [liability("idris", source, crosses_forbids=False)]
    episode, corrections = enforced(with_turn(judged(fired=fired)))
    assert [(f.member, f.source) for f in episode.judgement.turns[1].fired] == [("idris", real)]
    assert corrections == [("misplaced_id", "judgement.turns[1].fired[0].source")]


def scarred() -> Encounter:
    """Hasna, scarred Known to the Unseen, beside Tariq, scarred Known to Pay: two scars whose ids
    begin alike."""
    data = dune_setup()
    roster = {entry["member"]: entry for entry in data["roster"]}
    roster["hasna"]["scars"] = ["known-to-the-unseen"]
    roster["tariq"]["scars"] = ["known-to-pay"]
    data["loadout"]["forward"] = forward("hasna", "tariq")
    return assemble(data)


SCARRED = scarred()


# Gate 5 counts these: a repair that guessed would hide an invention.
@pytest.mark.parametrize(
    ("encounter", "named"),
    [
        pytest.param(PAIR, "idris-dance", id="names-nothing"),
        pytest.param(PAIR, "song", id="the-end-of-a-trait"),
        pytest.param(PAIR, "work", id="a-word-inside-a-trait"),
        pytest.param(SCARRED, "known-to", id="begins-two-members-scars"),
        pytest.param(SCARRED, "to-pay", id="the-end-of-a-scar"),
        # One word is a scene word ("sand", "sun", "salt"), never a shortening.
        pytest.param(HASNA_AND_IDRIS, "sand", id="the-first-word-of-a-held-wound"),
    ],
)
def test_an_id_that_shortens_no_cost_or_several_stays_an_invented_reference(
    encounter: Encounter, named: str
) -> None:
    episode, corrections = enforced(named_as_a_piece(named, encounter), encounter)
    assert as_pieces(episode) == ([], (), ())
    assert corrections == [("invented_reference", where) for where in AS_A_PIECE]


@pytest.mark.parametrize(
    ("encounter", "member", "source"),
    [
        pytest.param(PAIR, "tariq", "work-song", id="shortens-another-members-trait"),
        pytest.param(PAIR, "idris", "idris-dance", id="names-nothing"),
        pytest.param(SCARRED, "hasna", "known-to", id="begins-two-members-scars"),
    ],
)
def test_a_fired_source_that_shortens_no_cost_of_its_members_alone_stays_an_invention(
    encounter: Encounter, member: str, source: str
) -> None:
    data = staged_for(with_turn(judged(fired=[liability(member, source)])), encounter)
    episode, corrections = enforced(data, encounter)
    assert episode.judgement.turns[1].fired == ()
    assert corrections == [("invented_liability", "judgement.turns[1].fired[0]")]


# --- one entry per piece --------------------------------------------------------------------------


def test_each_piece_keeps_one_assessment_its_first_decisive_one_else_its_first() -> None:
    episode, corrections = enforced(
        with_pieces(
            ("tariq", "helps"),
            ("idris", "helps"),
            ("rope-hard-hands", "decisive"),  # Tariq's scar: his decisive entry
            ("tariq-quick-feet", "backfires"),  # Tariq's trait, after his decisive entry
            ("idris", "hinders"),  # Idris again, named directly
            ("salt-cake", "decisive"),
            ("salt-cake", "decisive"),
        )
    )
    assert assessed(episode) == [
        ("idris", "helps"),
        ("tariq", "decisive"),
        ("salt-cake", "decisive"),
    ]
    # One correction at most for every entry sent: a credited one is credited or merged, a
    # direct duplicate trimmed.
    assert corrections == [
        ("liability_as_piece", "judgement.pieces[2]"),
        ("liability_merged", "judgement.pieces[3]"),
        ("shape", "judgement.pieces[0]"),
        ("shape", "judgement.pieces[4]"),
        ("shape", "judgement.pieces[6]"),
    ]


def test_a_beat_lights_each_piece_once_where_it_is_first_named() -> None:
    lights = ["idris", "idris-work-song", "salt-cake", "salt-cake", "tariq-quick-feet", "tariq"]
    episode, corrections = enforced(with_beats(a_beat(lights=lights)))
    assert first_beat(episode).lights == ("idris", "salt-cake", "tariq")
    assert corrections == [
        ("liability_as_piece", "turns[0].beats[0].lights[4]"),
        ("liability_merged", "turns[0].beats[0].lights[1]"),
        ("shape", "turns[0].beats[0].lights[3]"),
        ("shape", "turns[0].beats[0].lights[5]"),
    ]


def test_a_debrief_line_for_someone_not_forward_is_dropped() -> None:
    data = episode_data()
    data["aftermath"]["debrief"] = [
        {"member": member, "line": "We got through."} for member in ("idris", "nadira", "tariq")
    ]
    episode, corrections = enforced(data)
    assert [line.member for line in episode.aftermath.debrief] == ["idris", "tariq"]
    assert corrections == [("invented_reference", "aftermath.debrief[1]")]


# --- what a turn says happened --------------------------------------------------------------------


def with_turn(turn: dict[str, Any], index: int = 1, spent: tuple[str, ...] = ()) -> EpisodeData:
    """An episode whose judged turn `index` is `turn`, the others ending with none."""
    turns = [judged(), judged(), judged()]
    turns[index] = turn
    return episode_data(turns, spent=spent)


def test_a_fired_cost_the_member_could_not_have_is_dropped() -> None:
    fired = [
        liability("idris", "spent"),  # weary and forward: Spent
        liability("nadira", "nadira-light-fingers"),  # back row
        liability("idris", "idris-work-song"),
        liability("idris", "tariq-quick-feet"),  # another member's trait
        liability("tariq", "rope-hard-hands"),  # a scar
        liability("tariq", "spent"),  # not weary
        liability("tariq", "sand-in-the-lungs"),  # a wound Tariq does not hold
    ]
    episode, corrections = enforced(with_turn(judged(fired=fired)))
    assert [(f.member, f.source) for f in episode.judgement.turns[1].fired] == [
        ("idris", "spent"),
        ("idris", "idris-work-song"),
        ("tariq", "rope-hard-hands"),
    ]
    assert corrections == [
        ("invented_liability", f"judgement.turns[1].fired[{index}]") for index in (1, 3, 5, 6)
    ]


def test_what_acted_is_credited_as_lights_are() -> None:
    acted = [
        "idris",
        "nadira",  # back row
        "idris-work-song",  # Idris's own trait, and Idris acted already
        "singing-dune",  # the challenge is no committed piece
        "crew",  # nor is the caravan as a whole
        "salt-cake",
        "salt-cake",  # named a second time
        "tariq-quick-feet",  # Tariq's own trait: credited to him
    ]
    episode, corrections = enforced(with_turn(judged(acted=acted)))
    assert episode.judgement.turns[1].acted == ("idris", "salt-cake", "tariq")
    path = "judgement.turns[1].acted"
    assert corrections == [
        ("invented_reference", f"{path}[1]"),
        ("liability_as_piece", f"{path}[7]"),
        ("liability_merged", f"{path}[2]"),
        ("misplaced_id", f"{path}[3]"),
        ("misplaced_id", f"{path}[4]"),
        ("shape", f"{path}[6]"),
    ]


# --- the consequence a turn ends with -------------------------------------------------------------

# Hasna, holding sand-in-the-lungs, beside Idris.
HASNA_AND_IDRIS = dune_encounter("hasna", "idris")


@pytest.mark.parametrize(
    ("encounter", "consequence", "target", "spent"),
    [
        pytest.param(PAIR, "no-such-entry", None, (), id="unknown-entry"),
        pytest.param(
            PAIR, "singing-dune-runner-buried", "idris", (), id="entry-of-a-variant-not-rolled"
        ),
        pytest.param(PAIR, "salt-pan-broker-knotted", "idris", (), id="another-challenges-entry"),
        pytest.param(PAIR, SWALLOWED, None, (), id="member-entry-without-a-target"),
        pytest.param(PAIR, SWALLOWED, "blue-bead", (), id="item-on-a-member-entry"),
        pytest.param(PAIR, SWALLOWED, "nadira", (), id="member-in-the-back-row"),
        pytest.param(PAIR, LULLED, "tariq", (), id="rest-on-a-member-not-spent"),
        pytest.param(HASNA_AND_IDRIS, SWALLOWED, "hasna", (), id="wound-on-its-cards-holder"),
        pytest.param(BROKER, "salt-pan-broker-long-road", None, (), id="item-entry-without-one"),
        pytest.param(BROKER, "salt-pan-broker-long-road", "nadira", (), id="member-on-an-item"),
        pytest.param(
            BROKER, "salt-pan-broker-long-road", "salt-cake", (), id="item-nobody-carries"
        ),
        pytest.param(
            BROKER,
            "salt-pan-broker-long-road",
            "brass-scales",
            ("brass-scales",),
            id="item-spent-on-the-ask",
        ),
    ],
)
def test_a_pick_its_encounter_does_not_allow_is_cleared_with_its_target(
    encounter: Encounter, consequence: str, target: str | None, spent: tuple[str, ...]
) -> None:
    data = staged_for(with_turn(judged(consequence, target), spent=spent), encounter)
    episode, corrections = enforced(data, encounter)
    turn = episode.judgement.turns[1]
    assert (turn.consequence, turn.target) == (None, None)
    assert corrections == [("invalid_consequence", "judgement.turns[1].consequence")]


@pytest.mark.parametrize(
    ("consequence", "kept"),
    [
        pytest.param(DAY_LOST, DAY_LOST, id="on-a-caravan-entry"),
        pytest.param(None, None, id="beside-no-pick"),
    ],
)
def test_a_stray_target_is_cleared_and_the_pick_kept(
    consequence: str | None, kept: str | None
) -> None:
    episode, corrections = enforced(with_turn(judged(consequence, "idris")))
    turn = episode.judgement.turns[1]
    assert (turn.consequence, turn.target) == (kept, None)
    assert corrections == [("shape", "judgement.turns[1].target")]


TAKEN = "singing-dune-whistler-taken"  # the grave entry of the rolled forbids, whistling


@pytest.mark.parametrize(
    ("named", "real"),
    [
        pytest.param("singing-dune-taken", TAKEN, id="a-word-dropped-from-the-middle"),
        pytest.param("whistler-taken", TAKEN, id="the-challenges-prefix-dropped"),
        pytest.param("singing-dune-name", "singing-dune-name-carried", id="cut-short"),
    ],
)
def test_a_consequence_id_that_shortens_exactly_one_entry_is_repaired_as_misplaced(
    named: str, real: str
) -> None:
    crossing = liability("idris", "idris-work-song")
    target = "idris" if real == TAKEN else None
    episode, corrections = enforced(with_turn(judged(named, target, fired=[crossing])))
    turn = episode.judgement.turns[1]
    assert (turn.consequence, turn.target) == (real, target)
    assert corrections == [("misplaced_id", "judgement.turns[1].consequence")]


@pytest.mark.parametrize(
    "named",
    [
        pytest.param("singing-dune", id="shortens-several"),
        pytest.param("lulled", id="a-single-word"),
        pytest.param("singing-dune-whistler-gone", id="a-word-no-entry-has"),
        pytest.param("taken-whistler", id="words-out-of-order"),
    ],
)
def test_a_consequence_id_that_shortens_no_entry_or_several_stays_invalid(named: str) -> None:
    episode, corrections = enforced(with_turn(judged(named, "idris")))
    turn = episode.judgement.turns[1]
    assert (turn.consequence, turn.target) == (None, None)
    assert corrections == [("invalid_consequence", "judgement.turns[1].consequence")]


@pytest.mark.parametrize("ask", ["met", "unmet"])
@pytest.mark.parametrize("forward", [("idris", "tariq"), ("idris",)], ids=["pair", "alone"])
def test_a_crossing_the_arbiter_claims_for_its_members_own_cost_stands_as_claimed(
    ask: str, forward: tuple[str, ...]
) -> None:
    # The server holds no table of what a cost needs or when a line can be crossed: whatever
    # anyone carries and wherever the ask stands, the crossing is the arbiter's judgement, and
    # the grave pick it licenses stands (ADR-0013). The bake-off measures such claims instead.
    encounter = dune_encounter(*forward)
    crossing = liability("idris", "idris-work-song")
    data = staged_for(with_turn(judged(TAKEN, "idris", fired=[crossing], ask=ask)), encounter)
    episode, corrections = enforced(data, encounter)
    turn = episode.judgement.turns[1]
    assert [(f.source, f.crosses_forbids) for f in turn.fired] == [("idris-work-song", True)]
    assert (turn.consequence, turn.target) == (TAKEN, "idris")
    assert corrections == []


def test_a_spent_after_a_rest_is_dropped_on_the_way_through() -> None:
    # The rule itself is the consequence rules' (`test_arbiter_consequences.py`); enforce hands
    # them the episode and returns their corrections after its own.
    spent = liability("idris", "spent", crosses_forbids=False)
    data = episode_data([judged(LULLED, "idris"), judged(fired=[spent]), judged()])
    episode, corrections = enforced(data)
    assert episode.judgement.turns[1].fired == ()
    assert corrections == [("stale_spent", "judgement.turns[1].fired[0]")]


# --- items spent on the ask -----------------------------------------------------------------------


def test_a_spent_item_no_forward_member_carries_is_dropped_and_a_second_naming_trimmed() -> None:
    spent = [
        "salt-cake",
        "gourd-of-water",  # in the content, but carried by nobody
        "blue-bead",
        "salt-cake",  # named a second time
        "idris",  # a forward member, not an item
        "blue-bead",
        "gourd-of-water",  # invented again: dropped as invented, not trimmed
    ]
    result = enforce(make_episode(spent=spent), PAIR)
    # The order sent is kept, not the loadout's.
    assert result.episode.judgement.spent_on_ask == ("salt-cake", "blue-bead")
    assert found(result.corrections) == [
        ("invented_reference", "judgement.spent_on_ask[1]"),
        ("invented_reference", "judgement.spent_on_ask[4]"),
        ("invented_reference", "judgement.spent_on_ask[6]"),
        ("shape", "judgement.spent_on_ask[3]"),
        ("shape", "judgement.spent_on_ask[5]"),
    ]


def test_an_item_carried_by_someone_who_stayed_back_cannot_be_spent() -> None:
    # Tariq stays in the back row, so his salt cake is not in the loadout.
    result = enforce(make_episode(spent=["blue-bead", "salt-cake"]), dune_encounter("idris"))
    assert result.episode.judgement.spent_on_ask == ("blue-bead",)
    assert found(result.corrections) == [("invented_reference", "judgement.spent_on_ask[1]")]


def test_items_spent_on_the_ask_leave_the_episode_as_it_was() -> None:
    # Every carried item spent, and every turn ending with a good consequence.
    episode = make_episode(
        [judged(LULLED, "idris"), judged("singing-dune-name-carried"), judged()],
        spent=["blue-bead", "iron-needle", "salt-cake"],
    )
    result = enforce(episode, PAIR)
    assert result.corrections == ()
    assert result.episode == episode


# --- pictures -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("actor", "fallback"),
    [
        pytest.param("idris", IDRIS, id="member-gets-their-portrait"),
        pytest.param("singing-dune", MAIN, id="challenge-gets-the-main-plate"),
        pytest.param("crew", MAIN, id="crew-gets-the-main-plate"),
    ],
)
@pytest.mark.parametrize(
    "bad",
    [
        pytest.param("crew.nadira", id="off-the-menu"),
        pytest.param(VIGNETTE, id="vignette-before-turn-3"),
    ],
)
def test_a_bad_picture_falls_back_for_its_actor(actor: str, fallback: str, bad: str) -> None:
    episode, corrections = enforced(with_beats(a_beat(actor, pictures=[bad, "mood.sand-still"])))
    assert first_beat(episode).pictures == (fallback, "mood.sand-still")
    assert corrections == [("bad_picture", "turns[0].beats[0].pictures[0]")]


def test_a_fallback_already_on_the_page_is_not_shown_twice() -> None:
    episode, corrections = enforced(with_beats(a_beat(pictures=["mood.nowhere", IDRIS])))
    assert first_beat(episode).pictures == (IDRIS,)
    assert corrections == [("bad_picture", "turns[0].beats[0].pictures[0]")]


def test_a_vignette_is_kept_in_turn_3() -> None:
    episode, corrections = enforced(with_beats(a_beat(pictures=[VIGNETTE]), turn=2))
    assert episode.turns[2].beats[0].pictures == (VIGNETTE,)
    assert corrections == []


def test_a_bad_aftermath_picture_falls_back_to_the_main_plate() -> None:
    data = episode_data()
    data["aftermath"]["picture"] = "crew.hasna"
    episode, corrections = enforced(data)
    assert episode.aftermath.picture == MAIN
    assert corrections == [("bad_picture", "aftermath.picture")]


# --- shape ----------------------------------------------------------------------------------------


def test_beats_beyond_five_in_a_turn_are_trimmed() -> None:
    lines = [f"Beat {index}." for index in range(7)]
    episode, corrections = enforced(with_beats(*(a_beat(line=line) for line in lines)))
    assert [b.line for b in episode.turns[0].beats] == lines[:5]
    assert corrections == [("shape", "turns[0].beats[5]"), ("shape", "turns[0].beats[6]")]


def test_dropped_beats_do_not_count_toward_the_five() -> None:
    beats = [a_beat(line=f"Beat {index}.") for index in range(5)]
    episode, corrections = enforced(with_beats(a_beat("a-stranger"), *beats))
    assert len(episode.turns[0].beats) == 5
    assert corrections == [("invented_reference", "turns[0].beats[0]")]


def test_pictures_beyond_two_on_a_page_are_trimmed() -> None:
    pictures = [IDRIS, "item.blue-bead", "mood.sand-still"]
    episode, corrections = enforced(with_beats(a_beat(pictures=pictures)))
    assert first_beat(episode).pictures == (IDRIS, "item.blue-bead")
    assert corrections == [("shape", "turns[0].beats[0].pictures[2]")]


@pytest.mark.parametrize(("actor", "fallback"), [("tariq", TARIQ), ("singing-dune", MAIN)])
def test_a_page_without_a_picture_gets_the_fallback(actor: str, fallback: str) -> None:
    episode, corrections = enforced(with_beats(a_beat(actor, pictures=[])))
    assert first_beat(episode).pictures == (fallback,)
    assert corrections == [("shape", "turns[0].beats[0].pictures")]


def test_deciding_lines_beyond_three_are_trimmed() -> None:
    data = episode_data()
    data["judgement"]["deciding"] = [f"Line {index}." for index in range(5)]
    episode, corrections = enforced(data)
    assert episode.judgement.deciding == ("Line 0.", "Line 1.", "Line 2.")
    assert corrections == [("shape", "judgement.deciding[3]"), ("shape", "judgement.deciding[4]")]


def test_a_members_second_debrief_line_is_dropped() -> None:
    data = episode_data()
    data["aftermath"]["debrief"] = [
        {"member": "idris", "line": "First."},
        {"member": "tariq", "line": "Mine."},
        {"member": "idris", "line": "Second."},
    ]
    episode, corrections = enforced(data)
    assert [(d.member, d.line) for d in episode.aftermath.debrief] == [
        ("idris", "First."),
        ("tariq", "Mine."),
    ]
    assert corrections == [("shape", "aftermath.debrief[2]")]


# --- the consequence rules, after the reference checks --------------------------------------------


def test_the_consequence_rules_clamp_after_enforces_own_corrections() -> None:
    data = episode_data(
        [
            judged(SWALLOWED, "nadira"),
            # Idris has no quick feet to cross with, so the grave pick is left without a cause.
            judged(
                "singing-dune-whistler-taken",
                "idris",
                fired=[liability("idris", "tariq-quick-feet")],
            ),
            judged(),
        ]
    )
    data["turns"][0]["beats"].append(a_beat("a-stranger"))
    result = enforce(Episode.model_validate(data), PAIR)
    assert [turn.consequence for turn in result.episode.judgement.turns] == [None, None, None]
    # enforce's corrections first, in the order it made them, then the consequence rules'.
    assert [(c.kind, c.where) for c in result.corrections] == [
        ("invalid_consequence", "judgement.turns[0].consequence"),
        ("invented_liability", "judgement.turns[1].fired[0]"),
        ("invented_reference", "turns[0].beats[1]"),
        # The rules read the episode enforce handed them, where the fired cost is gone.
        ("grave_without_cause", "judgement.turns[1].consequence"),
    ]


# --- whether a dropped invention changed what the crew gained or lost -----------------------------


def effects(data: EpisodeData, encounter: Encounter = PAIR) -> dict[tuple[str, str], bool | None]:
    """Each correction's (kind, where), with whether its drop changed the outcome."""
    result = enforce(Episode.model_validate(data), encounter)
    return {(c.kind, c.where): c.moved_outcome for c in result.corrections}


@pytest.mark.parametrize(
    "invented",
    [
        pytest.param(liability("idris", "tariq-quick-feet"), id="another-members-trait"),
        pytest.param(liability("idris", "sand-in-the-lungs"), id="a-wound-not-held"),
        pytest.param(liability("tariq", "spent"), id="spent-for-a-member-not-spent"),
    ],
)
def test_an_invented_crossing_whose_drop_lost_the_grave_it_licensed_changed_the_outcome(
    invented: dict[str, Any],
) -> None:
    # The owner tolerates an invented detail only when its drop changes no gain or loss.
    member = invented["member"]
    data = with_turn(judged(TAKEN, member, fired=[invented]))
    assert effects(data) == {
        ("invented_liability", "judgement.turns[1].fired[0]"): True,
        ("grave_without_cause", "judgement.turns[1].consequence"): None,
    }


@pytest.mark.parametrize(
    "turn",
    [
        # The grave stands on the member's own crossing, with the invention or without it.
        pytest.param(
            judged(
                TAKEN,
                "idris",
                fired=[
                    liability("idris", "tariq-quick-feet"),
                    liability("idris", "idris-work-song"),
                ],
            ),
            id="beside-a-real-crossing",
        ),
        pytest.param(judged(fired=[liability("idris", "tariq-quick-feet")]), id="beside-no-pick"),
        pytest.param(
            judged(SWALLOWED, "tariq", fired=[liability("idris", "tariq-quick-feet")]),
            id="beside-a-pick-it-licenses-nothing-for",
        ),
    ],
)
def test_an_invented_cost_whose_drop_moved_no_pick_changed_nothing(turn: dict[str, Any]) -> None:
    assert effects(with_turn(turn))[("invented_liability", "judgement.turns[1].fired[0]")] is False


def test_an_invention_in_the_story_or_an_uncarried_item_spent_changes_nothing() -> None:
    # The outcome reads the turns' fired costs, asks and picks and the items spent on the ask;
    # an item nobody forward carries never leaves the loadout.
    data = with_beats(
        a_beat("a-stranger"), a_beat(item="gourd-of-water"), a_beat(lights=["nadira"])
    )
    data["judgement"]["spent_on_ask"] = ["gourd-of-water"]
    data["judgement"]["pieces"] = [{"piece": "nadira", "effect": "helps", "reason": "She did."}]
    data["aftermath"]["debrief"].append({"member": "nadira", "line": "I was there."})
    judged_effects = effects(data)
    assert judged_effects == {
        ("invented_reference", "turns[0].beats[0]"): False,
        ("invented_reference", "turns[0].beats[1].item"): False,
        ("invented_reference", "turns[0].beats[2].lights[0]"): False,
        ("invented_reference", "judgement.spent_on_ask[0]"): False,
        ("invented_reference", "judgement.pieces[0]"): False,
        ("invented_reference", "aftermath.debrief[1]"): False,
    }


def test_a_correction_that_is_no_invention_is_not_judged_for_its_effect() -> None:
    data = with_turn(judged("no-such-entry", "idris"))
    data["turns"][0]["beats"][0]["pictures"] = ["crew.nadira", "mood.nowhere", MAIN]
    judged_effects = effects(data)
    assert set(judged_effects.values()) == {None}
    assert {kind for kind, _ in judged_effects} == {"invalid_consequence", "bad_picture", "shape"}


# --- what cannot be repaired ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("judged_turns", "narrated_turns"),
    [(2, 3), (4, 3), (3, 2), (3, 4), (0, 0)],
)
def test_an_episode_without_exactly_three_turns_is_rejected(
    judged_turns: int, narrated_turns: int
) -> None:
    data = episode_data()
    data["judgement"]["turns"] = [judged()] * judged_turns
    data["turns"] = [{"title": "A turn", "beats": [beat()]}] * narrated_turns
    with pytest.raises(EpisodeRejected, match="3 turns"):
        enforce(Episode.model_validate(data), PAIR)


@pytest.mark.parametrize(
    "beats",
    [pytest.param([], id="no-beats"), pytest.param([a_beat("nadira")], id="every-beat-dropped")],
)
def test_a_turn_left_without_beats_is_rejected(beats: list[dict[str, Any]]) -> None:
    with pytest.raises(EpisodeRejected, match="turn 2"):
        enforce(Episode.model_validate(with_beats(*beats, turn=1)), PAIR)


# --- a turn's beats, one at a time, as they stream ------------------------------------------------


def test_a_turns_corrections_are_ordered_beat_by_beat() -> None:
    data = with_beats(
        a_beat("idris", pictures=["mood.nowhere"]),
        a_beat("challenge.singing-dune.main"),
        a_beat("a-stranger"),
        a_beat("idris", item="gourd-of-water"),
    )
    result = enforce(Episode.model_validate(data), PAIR)
    assert [(c.kind, c.where) for c in result.corrections] == [
        ("bad_picture", "turns[0].beats[0].pictures[0]"),
        ("misplaced_id", "turns[0].beats[1].actor"),
        ("invented_reference", "turns[0].beats[2]"),
        ("invented_reference", "turns[0].beats[3].item"),
    ]


def test_a_sixth_kept_beat_is_trimmed_before_its_references_are_read() -> None:
    beats = [a_beat(line=f"Beat {index}.") for index in range(5)]
    data = with_beats(*beats, a_beat(item="gourd-of-water"))
    result = enforce(Episode.model_validate(data), PAIR)
    assert [(c.kind, c.where) for c in result.corrections] == [("shape", "turns[0].beats[5]")]


# --- the judgement alone, as the streamed episode reads it ----------------------------------------


@pytest.mark.parametrize(
    ("data", "a_drop_moved_the_outcome"),
    [
        pytest.param(
            with_turn(judged(TAKEN, "idris", fired=[liability("idris", "tariq-quick-feet")])),
            True,
            id="an-invented-fired-cost-that-licensed-a-grave",
        ),
        pytest.param(
            with_turn(judged(fired=[liability("idris", "tariq-quick-feet")])),
            False,
            id="an-invented-fired-cost-beside-no-pick",
        ),
        pytest.param(
            episode_data(spent=["gourd-of-water"]), False, id="an-invented-spent-item"
        ),
        pytest.param(
            {
                **episode_data(),
                "judgement": {
                    **episode_data()["judgement"],
                    "pieces": [{"piece": "nadira", "effect": "helps", "reason": "She did."}],
                },
            },
            False,
            id="an-invented-assessed-piece",
        ),
        pytest.param(episode_data(), False, id="nothing-invented"),
    ],
)
def test_a_judgement_is_repaired_alone_as_within_its_episode(
    data: EpisodeData, a_drop_moved_the_outcome: bool
) -> None:
    # Whether a dropped invention moved the outcome needs only the judgement: the rules that
    # decide the outcome read nothing else.
    episode = Episode.model_validate(data)
    judgement, moved = enforce_judgement(episode.judgement, PAIR)
    assert moved is a_drop_moved_the_outcome
    enforced = enforce(episode, PAIR)
    assert clamp_judgement(judgement, PAIR)[0] == enforced.episode.judgement
    assert moved is any(c.moved_outcome for c in enforced.corrections)
