"""Making a parsed episode legal for its encounter: invented references are dropped or cleared,
invalid fired costs and consequence picks removed, bad pictures fall back, the shape is trimmed,
the consequence rules clamp last, and the two unrepairable shapes are rejected. Every change is
one correction."""

from typing import Any

import pytest

from narrative_rogue.arbiter.corrections import Correction
from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.enforce import EpisodeRejected, enforce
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
        pytest.param("item", "salt-cake", "iron-needle", id="item-the-actor-does-not-carry"),
        pytest.param("target", "nadira", "singing-dune", id="target-in-the-back-row"),
        pytest.param("target", "a-stranger", "salt-cake", id="target-invented"),
        pytest.param("target", "gourd-of-water", "ask-leave-at-sunset", id="target-the-rite"),
        pytest.param(
            "target", "idris-work-song", "we-pour-the-first-water", id="target-a-custom"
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
        ("invented_reference", "turns[0].beats[3].item"),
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
        ("invented_reference", "turns[0].beats[0].lights[5]"),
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
        ("invented_reference", "judgement.pieces[4]"),
        # Tariq's own scar, credited to Tariq, who is assessed already.
        ("liability_as_piece", "judgement.pieces[5]"),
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
            ("spent", "hinders"),  # Idris arrived Spent, but Spent is held by no one
        ),
        HASNA_AND_IDRIS,
    )
    assert assessed(episode) == [("idris", "backfires"), ("hasna", "hinders")]
    assert corrections == [
        ("invented_reference", "judgement.pieces[2]"),
        ("invented_reference", "judgement.pieces[3]"),
        ("invented_reference", "judgement.pieces[4]"),
        ("liability_as_piece", "judgement.pieces[0]"),
        ("liability_as_piece", "judgement.pieces[1]"),
    ]


def test_a_forward_members_own_trait_or_wound_lit_on_a_beat_is_credited_to_them() -> None:
    lights = ["idris-sweet-tongue", "sand-in-the-lungs", "rope-hard-hands", "spent", "blue-bead"]
    episode, corrections = enforced(with_beats(a_beat(lights=lights)), HASNA_AND_IDRIS)
    assert first_beat(episode).lights == ("idris", "hasna", "blue-bead")
    assert corrections == [
        ("invented_reference", "turns[0].beats[0].lights[2]"),
        ("invented_reference", "turns[0].beats[0].lights[3]"),
        ("liability_as_piece", "turns[0].beats[0].lights[0]"),
        ("liability_as_piece", "turns[0].beats[0].lights[1]"),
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
        ("liability_as_piece", "judgement.pieces[3]"),
        ("shape", "judgement.pieces[0]"),
        ("shape", "judgement.pieces[4]"),
        ("shape", "judgement.pieces[6]"),
    ]


def test_a_beat_lights_each_piece_once_where_it_is_first_named() -> None:
    lights = ["idris", "idris-work-song", "salt-cake", "salt-cake", "tariq-quick-feet", "tariq"]
    episode, corrections = enforced(with_beats(a_beat(lights=lights)))
    assert first_beat(episode).lights == ("idris", "salt-cake", "tariq")
    assert corrections == [
        ("liability_as_piece", "turns[0].beats[0].lights[1]"),
        ("liability_as_piece", "turns[0].beats[0].lights[4]"),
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
        ("invented_reference", f"{path}[3]"),
        ("invented_reference", f"{path}[4]"),
        ("liability_as_piece", f"{path}[2]"),
        ("liability_as_piece", f"{path}[7]"),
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


def test_a_spent_after_a_rest_is_dropped_on_the_way_through() -> None:
    # The rule itself is the consequence rules' (`test_arbiter_consequences.py`); enforce hands
    # them the episode and returns their corrections after its own.
    spent = liability("idris", "spent", crosses_forbids=False)
    data = episode_data([judged(LULLED, "idris"), judged(fired=[spent]), judged()])
    episode, corrections = enforced(data)
    assert episode.judgement.turns[1].fired == ()
    assert corrections == [("invented_liability", "judgement.turns[1].fired[0]")]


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
