"""The server's harm rules: each turn's budget, the catastrophe rule, the wound caps, and who is
Lost. Every dropped harm and changed grade is recorded as a correction."""

from typing import Any

import pytest

from narrative_rogue.arbiter.corrections import Correction
from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.episode import Episode, Grade
from narrative_rogue.arbiter.harm import clamp_harm, members_lost
from tests.arbiter_support import (
    dune_encounter,
    item_lost,
    judged,
    liability,
    make_episode,
    wound,
)

# Idris (weary, so Spent; carries the blue bead and the iron needle) and Tariq (carries the salt
# cake; a scar). The rolled forbids line is whistling, which Idris's work-song can cross.
PAIR = dune_encounter()
# The pair plus Nadira (weary, carries nothing).
TRIO = dune_encounter("idris", "tariq", "nadira")
# Tariq alone.
LONE = dune_encounter("tariq")
# Hasna (holds the wound sand-in-the-lungs) with Idris and Tariq.
WITH_HASNA = dune_encounter("hasna", "idris", "tariq")

Harm = tuple[str, str, str]


def kept(episode: Episode) -> list[list[Harm]]:
    """Each turn's surviving harm as (kind, member, card or item)."""
    return [
        [(c.kind, c.member, c.card_or_item) for c in turn.consequences]
        for turn in episode.judgement.turns
    ]


def harm(consequence: dict[str, Any]) -> Harm:
    return (consequence["kind"], consequence["member"], consequence["card_or_item"])


def found(corrections: list[Correction]) -> set[tuple[str, str]]:
    return {(correction.kind, correction.where) for correction in corrections}


def at(turn: int, index: int) -> str:
    """The path of a consequence: turn counted from 0, as in the episode's lists."""
    return f"judgement.turns[{turn}].consequences[{index}]"


# --- the turn budget -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("outcome", "allowed"),
    [("triumph", 0), ("success", 0), ("mixed", 1), ("setback", 2)],
)
def test_each_turn_keeps_only_the_harm_its_grade_allows(outcome: str, allowed: int) -> None:
    losses = [
        item_lost("idris", "blue-bead"),
        item_lost("idris", "iron-needle"),
        item_lost("tariq", "salt-cake"),
    ]
    episode = make_episode([judged("mixed"), judged(outcome, *losses), judged("mixed")])
    clamped, corrections = clamp_harm(episode, PAIR)
    assert kept(clamped) == [[], [harm(loss) for loss in losses[:allowed]], []]
    assert found(corrections) == {
        ("harm_over_budget", at(1, index)) for index in range(allowed, len(losses))
    }


def test_the_budget_counts_each_kinds_own_steps() -> None:
    heavy = tuple(
        kind.model_copy(update={"steps": 2}) if kind.id == "wound" else kind
        for kind in PAIR.consequence_kinds
    )
    encounter = PAIR.model_copy(update={"consequence_kinds": heavy})
    episode = make_episode(
        [
            judged("mixed", wound("idris"), item_lost("tariq", "salt-cake")),
            judged("setback", wound("tariq"), item_lost("idris", "blue-bead")),
            judged("mixed"),
        ]
    )
    clamped, corrections = clamp_harm(episode, encounter)
    # A two-step wound does not fit a mixed turn, but a one-step loss after it does; in a setback
    # the wound uses the whole budget.
    assert kept(clamped) == [
        [("item-lost", "tariq", "salt-cake")],
        [("wound", "tariq", "cracked-hands")],
        [],
    ]
    assert found(corrections) == {("harm_over_budget", at(0, 0)), ("harm_over_budget", at(1, 1))}


def test_an_episode_within_every_rule_comes_back_unchanged() -> None:
    episode = make_episode(
        [
            judged("setback", wound("idris"), item_lost("tariq", "salt-cake")),
            judged("mixed", item_lost("idris", "blue-bead")),
            judged("success"),
        ],
        grade="setback",
    )
    clamped, corrections = clamp_harm(episode, PAIR)
    assert clamped == episode
    assert corrections == []


# --- the catastrophe rule ------------------------------------------------------------------------

WORK_SONG = ("idris", "idris-work-song")

INVALID_CATASTROPHES = [
    pytest.param(None, [liability(*WORK_SONG)], id="no-cause"),
    pytest.param(WORK_SONG, [], id="no-fired-liability"),
    pytest.param(
        ("idris", "idris-sweet-tongue"), [liability(*WORK_SONG)], id="cause-matches-no-liability"
    ),
    pytest.param(
        WORK_SONG, [liability(*WORK_SONG, crosses_forbids=False)], id="does-not-cross-forbids"
    ),
    pytest.param(
        ("nadira", "nadira-light-fingers"),
        [liability("nadira", "nadira-light-fingers")],
        id="back-row-member",
    ),
    pytest.param(
        ("idris", "tariq-quick-feet"),
        [liability("idris", "tariq-quick-feet")],
        id="trait-the-member-lacks",
    ),
    pytest.param(("tariq", "spent"), [liability("tariq", "spent")], id="spent-but-not-weary"),
]


@pytest.mark.parametrize(("cause", "liabilities"), INVALID_CATASTROPHES)
def test_a_catastrophe_without_a_valid_cause_becomes_a_clamped_setback(
    cause: tuple[str, str] | None, liabilities: list[dict[str, Any]]
) -> None:
    episode = make_episode(
        [
            judged("mixed"),
            judged("mixed"),
            judged(
                "catastrophe",
                wound("idris", "touched-by-the-unseen"),
                wound("idris", "singing-dune-sand-deaf"),
                item_lost("idris", "blue-bead"),
                cause=cause,
            ),
        ],
        grade="setback",
        liabilities=liabilities,
    )
    clamped, corrections = clamp_harm(episode, PAIR)
    assert clamped.judgement.turns[2].outcome is Grade.setback
    # As a setback, Idris keeps one wound (the per-member cap) and the loss (budget of 2).
    assert kept(clamped)[2] == [
        ("wound", "idris", "touched-by-the-unseen"),
        ("item-lost", "idris", "blue-bead"),
    ]
    assert found(corrections) == {
        ("catastrophe_downgraded", "judgement.turns[2].outcome"),
        ("wound_cap", at(2, 1)),
    }


@pytest.mark.parametrize(
    "cause",
    [
        pytest.param(WORK_SONG, id="trait"),
        pytest.param(("idris", "spent"), id="spent"),
        pytest.param(("hasna", "sand-in-the-lungs"), id="held-wound"),
        pytest.param(("tariq", "rope-hard-hands"), id="scar"),
    ],
)
def test_a_catastrophe_caused_by_a_fired_liability_crossing_forbids_stands(
    cause: tuple[str, str],
) -> None:
    episode = make_episode(
        [judged("mixed"), judged("catastrophe", cause=cause), judged("setback")],
        grade="catastrophe",
        liabilities=[
            liability("idris", "idris-sweet-tongue", crosses_forbids=False),
            liability(*cause),
        ],
    )
    clamped, corrections = clamp_harm(episode, WITH_HASNA)
    assert clamped.judgement.turns[1].outcome is Grade.catastrophe
    assert clamped.judgement.grade is Grade.catastrophe
    assert corrections == []


def test_a_valid_catastrophe_lifts_the_caps_for_the_cited_member_only() -> None:
    episode = make_episode(
        [
            judged("setback", wound("tariq", "cracked-hands")),
            judged("mixed", item_lost("idris", "iron-needle"), item_lost("tariq", "salt-cake")),
            judged(
                "catastrophe",
                wound("idris", "touched-by-the-unseen"),
                wound("idris", "singing-dune-sand-deaf"),
                item_lost("idris", "blue-bead"),
                wound("nadira", "owes-a-favour"),
                item_lost("tariq", "salt-cake"),
                wound("tariq", "singing-dune-half-buried"),
                cause=WORK_SONG,
            ),
        ],
        grade="catastrophe",
        liabilities=[liability(*WORK_SONG)],
    )
    clamped, corrections = clamp_harm(episode, TRIO)
    assert kept(clamped) == [
        [("wound", "tariq", "cracked-hands")],
        [("item-lost", "idris", "iron-needle")],
        [
            # Idris, cited: three steps and two wounds, past the budget and both caps.
            ("wound", "idris", "touched-by-the-unseen"),
            ("wound", "idris", "singing-dune-sand-deaf"),
            ("item-lost", "idris", "blue-bead"),
            # Nadira's wound is the crew's second: Idris's do not count toward the crew cap.
            ("wound", "nadira", "owes-a-favour"),
            # The others keep a setback's budget of two steps in the catastrophe turn.
            ("item-lost", "tariq", "salt-cake"),
        ],
    ]
    assert found(corrections) == {("harm_over_budget", at(1, 1)), ("harm_over_budget", at(2, 5))}
    assert clamped.judgement.turns[2].outcome is Grade.catastrophe
    assert clamped.judgement.grade is Grade.catastrophe
    assert members_lost(TRIO, clamped) == ("idris",)


def test_the_cited_members_harm_in_other_turns_keeps_the_caps() -> None:
    episode = make_episode(
        [
            judged("setback", wound("idris", "cracked-hands")),
            judged("setback", wound("idris", "owes-a-favour")),
            judged("catastrophe", wound("idris", "touched-by-the-unseen"), cause=WORK_SONG),
        ],
        grade="catastrophe",
        liabilities=[liability(*WORK_SONG)],
    )
    clamped, corrections = clamp_harm(episode, PAIR)
    assert kept(clamped) == [
        [("wound", "idris", "cracked-hands")],
        [],
        [("wound", "idris", "touched-by-the-unseen")],
    ]
    assert found(corrections) == {("wound_cap", at(1, 0))}


@pytest.mark.parametrize(
    ("turns", "turn_corrections"),
    [
        pytest.param(
            [judged("setback"), judged("setback"), judged("mixed")], set(), id="no-catastrophe-turn"
        ),
        pytest.param(
            [judged("setback"), judged("catastrophe"), judged("mixed")],
            {("catastrophe_downgraded", "judgement.turns[1].outcome")},
            id="only-an-invalid-catastrophe-turn",
        ),
    ],
)
def test_an_overall_catastrophe_without_a_valid_catastrophe_turn_becomes_setback(
    turns: list[dict[str, Any]], turn_corrections: set[tuple[str, str]]
) -> None:
    clamped, corrections = clamp_harm(make_episode(turns, grade="catastrophe"), PAIR)
    assert clamped.judgement.grade is Grade.setback
    assert found(corrections) == {("catastrophe_downgraded", "judgement.grade")} | turn_corrections


# --- the wound caps -------------------------------------------------------------------------------


def test_with_two_forward_each_member_takes_at_most_one_new_wound() -> None:
    episode = make_episode(
        [
            judged("setback", wound("idris", "cracked-hands"), item_lost("idris", "blue-bead")),
            judged("setback", wound("idris", "owes-a-favour"), wound("tariq", "cracked-hands")),
            judged("mixed"),
        ]
    )
    clamped, corrections = clamp_harm(episode, PAIR)
    # An item lost is harm but not a wound, so it does not count toward a wound cap.
    assert kept(clamped) == [
        [("wound", "idris", "cracked-hands"), ("item-lost", "idris", "blue-bead")],
        [("wound", "tariq", "cracked-hands")],
        [],
    ]
    assert found(corrections) == {("wound_cap", at(1, 0))}


def test_a_lone_member_has_no_per_member_cap_but_the_crew_cap_holds() -> None:
    episode = make_episode(
        [
            judged("setback", wound("tariq", "cracked-hands"), wound("tariq", "owes-a-favour")),
            judged("setback", wound("tariq", "touched-by-the-unseen")),
            judged("mixed"),
        ]
    )
    clamped, corrections = clamp_harm(episode, LONE)
    assert kept(clamped) == [
        [("wound", "tariq", "cracked-hands"), ("wound", "tariq", "owes-a-favour")],
        [],
        [],
    ]
    assert found(corrections) == {("wound_cap", at(1, 0))}


def test_the_crew_takes_at_most_two_new_wounds_keeping_the_earliest() -> None:
    episode = make_episode(
        [
            judged("setback", wound("tariq", "cracked-hands")),
            judged(
                "setback",
                wound("nadira", "owes-a-favour"),
                wound("idris", "touched-by-the-unseen"),
                item_lost("idris", "blue-bead"),
            ),
            judged("setback", wound("idris", "singing-dune-half-buried")),
        ]
    )
    clamped, corrections = clamp_harm(episode, TRIO)
    # Turn order first, then list order; a wound dropped by a cap uses none of the budget.
    assert kept(clamped) == [
        [("wound", "tariq", "cracked-hands")],
        [("wound", "nadira", "owes-a-favour"), ("item-lost", "idris", "blue-bead")],
        [],
    ]
    assert found(corrections) == {("wound_cap", at(1, 1)), ("wound_cap", at(2, 0))}


# --- who is Lost ----------------------------------------------------------------------------------


def lost_after(encounter: Encounter, *turns: dict[str, Any]) -> tuple[str, ...]:
    return members_lost(encounter, make_episode(list(turns)))


def test_a_held_wound_and_a_new_one_make_a_member_lost() -> None:
    turns = (judged("setback", wound("hasna")), judged("mixed"), judged("mixed"))
    assert lost_after(WITH_HASNA, *turns) == ("hasna",)


def test_scars_and_lost_items_never_count_toward_lost() -> None:
    # Tariq carries a scar; with one new wound and a lost item he still walks.
    turns = (
        judged("setback", wound("tariq"), item_lost("tariq", "salt-cake")),
        judged("mixed"),
        judged("mixed"),
    )
    assert lost_after(PAIR, *turns) == ()


def test_one_held_wound_alone_does_not_make_a_member_lost() -> None:
    assert lost_after(WITH_HASNA, judged("mixed"), judged("mixed"), judged("mixed")) == ()


def test_two_new_wounds_take_a_member_with_none_straight_to_lost() -> None:
    turns = (
        judged("setback", wound("tariq", "cracked-hands"), wound("tariq", "owes-a-favour")),
        judged("mixed"),
        judged("mixed"),
    )
    assert lost_after(LONE, *turns) == ("tariq",)
