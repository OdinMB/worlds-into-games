"""The server's rules for consequence picks: once per encounter, the grave rule, the wound caps,
who is Lost, and the consequences that stand. Every dropped pick is recorded as a correction and
clears its target with it."""

from typing import Any

import pytest

from narrative_rogue.arbiter.consequences import (
    AppliedConsequence,
    applied_consequences,
    clamp_consequences,
    members_lost,
)
from narrative_rogue.arbiter.corrections import Correction
from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.episode import Episode
from tests.arbiter_support import (
    CUT,
    DEBT,
    DOZE,
    LEG_CAUGHT,
    SAND_TAKES,
    SCRAPE,
    TOUCH,
    WIND_TAKES,
    extra,
    fixture_content,
    judged,
    liability,
    listed_dune,
    make_episode,
)

CONTENT = fixture_content()

# The rolled forbids line is whistling, whose grave entry takes its walker (`lost`).
TAKEN = "singing-dune-whistler-taken"
# With forbids running rolled instead, the grave entry is a wound with the dune's own card.
BURIED = "singing-dune-runner-buried"
DAY_LOST = "singing-dune-day-lost"  # bad, on the caravan
LULLED = "singing-dune-lulled"  # good, a rest on a member who arrived Spent

RUNNING = "singing-dune-forbids-running"
# Idris (arrived Spent; carries the blue bead and the iron needle) and Tariq (carries the salt
# cake; a scar).
PAIR = listed_dune("idris", "tariq")
PAIR_RUNNING = listed_dune("idris", "tariq", forbids=RUNNING)
# The pair plus Nadira.
TRIO = listed_dune("idris", "tariq", "nadira")
TRIO_RUNNING = listed_dune("idris", "tariq", "nadira", forbids=RUNNING)
LONE = listed_dune("tariq")
# Hasna, holding sand-in-the-lungs, with Idris and Tariq.
WITH_HASNA = listed_dune("hasna", "idris", "tariq")
WITH_HASNA_RUNNING = listed_dune("hasna", "idris", "tariq", forbids=RUNNING)

Pick = tuple[str | None, str | None]


def crossing(member: str) -> list[dict[str, Any]]:
    """A fired cost of `member`'s that crosses the forbids."""
    return [liability(member, "idris-work-song" if member == "idris" else "tariq-quick-feet")]


def grave(entry_id: str, member: str) -> dict[str, Any]:
    """A grave pick with its target's crossing cost in the same turn."""
    return judged(entry_id, member, fired=crossing(member))


def picks(episode: Episode) -> list[Pick]:
    return [(turn.consequence, turn.target) for turn in episode.judgement.turns]


def found(corrections: list[Correction]) -> list[tuple[str, str]]:
    return sorted((correction.kind, correction.where) for correction in corrections)


def at(turn: int) -> str:
    """The path of a turn's pick, the turn counted from 0 as in the episode's list."""
    return f"judgement.turns[{turn}].consequence"


def clamped(
    encounter: Encounter, *turns: dict[str, Any]
) -> tuple[list[Pick], list[tuple[str, str]], Episode]:
    episode, corrections = clamp_consequences(make_episode(list(turns)), encounter)
    return picks(episode), found(corrections), episode


def test_an_episode_within_every_rule_comes_back_unchanged() -> None:
    episode = make_episode(
        [judged(LULLED, "idris"), judged(CUT, "tariq"), grave(TAKEN, "idris")]
    )
    result, corrections = clamp_consequences(episode, PAIR)
    assert result == episode
    assert corrections == []


# --- the grave rule -------------------------------------------------------------------------------


def test_a_grave_pick_stands_with_its_targets_crossing_cost_in_the_same_turn() -> None:
    result, corrections, _ = clamped(PAIR, judged(), grave(TAKEN, "idris"), judged())
    assert result == [(None, None), (TAKEN, "idris"), (None, None)]
    assert corrections == []


@pytest.mark.parametrize(
    "turns",
    [
        pytest.param(
            [judged(fired=crossing("idris")), judged(TAKEN, "idris"), judged()],
            id="crossing-in-another-turn",
        ),
        pytest.param(
            [judged(), judged(TAKEN, "idris", fired=crossing("tariq")), judged()],
            id="crossing-on-another-member",
        ),
        pytest.param(
            [
                judged(),
                judged(
                    TAKEN,
                    "idris",
                    fired=[liability("idris", "idris-work-song", crosses_forbids=False)],
                ),
                judged(),
            ],
            id="cost-that-does-not-cross",
        ),
        pytest.param([judged(), judged(TAKEN, "idris"), judged()], id="nothing-fired"),
    ],
)
def test_a_grave_pick_without_its_targets_crossing_cost_that_turn_is_dropped_for_none(
    turns: list[dict[str, Any]],
) -> None:
    result, corrections, episode = clamped(PAIR, *turns)
    # No other entry takes its place: the turn ends with none.
    assert result == [(None, None), (None, None), (None, None)]
    assert corrections == [("grave_without_cause", at(1))]
    assert members_lost(PAIR, episode) == ()


# --- the ask a pick needs -------------------------------------------------------------------------

GIFT, DRY = "dune-gift", "dune-dry-crossing"


def asking(encounter: Encounter) -> Encounter:
    """The encounter with a good that needs the ask met (`GIFT`) and a bad that is the price of
    the ask still unmet at the end (`DRY`) on its list."""
    entries = (
        extra(GIFT, "good", "camp-job-gained", ask="met"),
        extra(DRY, "bad", "camp-job-lost", ask="unmet-at-end"),
    )
    core = encounter.challenge.model_copy(
        update={"consequences": (*encounter.challenge.consequences, *entries)}
    )
    return encounter.model_copy(update={"challenge": core})


ASKING = asking(PAIR)


@pytest.mark.parametrize(
    ("turns", "stands"),
    [
        pytest.param(
            [judged(GIFT, ask="met"), judged(ask="met"), judged(ask="met")], True,
            id="good-on-a-turn-whose-ask-is-met",
        ),
        pytest.param(
            [judged(GIFT), judged(ask="met"), judged(ask="met")], False,
            id="good-on-a-turn-whose-ask-is-unmet",
        ),
        pytest.param(
            [judged(), judged(GIFT), judged(LULLED, "idris", ask="met")], True,
            id="good-moved-back-from-a-picked-last-turn-whose-ask-is-met",
        ),
        pytest.param(
            [judged(GIFT), judged(), judged(LULLED, "idris", ask="met")], False,
            id="good-on-an-unmet-turn-before-one-left-without-a-pick",
        ),
        pytest.param(
            [judged(), judged(GIFT), judged(LULLED, "idris")], False,
            id="good-before-a-picked-last-turn-whose-ask-is-unmet",
        ),
        pytest.param(
            [judged(), judged(DRY), judged()], True, id="price-with-the-ask-unmet-to-the-end"
        ),
        pytest.param(
            [judged(), judged(DRY), judged(ask="met")], False,
            id="price-with-the-ask-met-at-the-end",
        ),
        pytest.param(
            [judged(ask="met"), judged(ask="met"), judged(DRY, ask="met")], False,
            id="price-on-a-turn-whose-ask-is-met",
        ),
        pytest.param(
            [judged(), judged(LULLED, "idris"), judged()], True, id="an-entry-that-needs-no-ask"
        ),
    ],
)
def test_a_pick_that_needs_the_ask_stands_only_when_the_recorded_ask_agrees(
    turns: list[dict[str, Any]], stands: bool
) -> None:
    index = next(n for n, turn in enumerate(turns) if turn["consequence"] is not None)
    result, corrections, _ = clamped(ASKING, *turns)
    sent = (turns[index]["consequence"], turns[index]["target"])
    assert result[index] == (sent if stands else (None, None))
    assert corrections == ([] if stands else [("invalid_consequence", at(index))])


def needing_the_ask_met_on_its_turn(encounter: Encounter) -> Encounter:
    """The encounter with its grave entry `TAKEN` earned only on a turn whose ask is met."""
    forbids = encounter.forbids
    entries = tuple(
        entry.model_copy(update={"ask": "met-this-turn"}) if entry.id == TAKEN else entry
        for entry in forbids.consequences
    )
    return encounter.model_copy(
        update={"forbids": forbids.model_copy(update={"consequences": entries})}
    )


GRAVE_NEEDS_THE_ASK = needing_the_ask_met_on_its_turn(PAIR)


def crossing_turn(ask: str) -> dict[str, Any]:
    """Idris's crossing and the grave pick it licenses, on a turn whose ask is `ask`."""
    return judged(TAKEN, "idris", fired=crossing("idris"), ask=ask)


@pytest.mark.parametrize(
    ("turns", "stands"),
    [
        pytest.param(
            [judged(ask="met"), crossing_turn("met"), judged(ask="met")], True,
            id="on-a-turn-whose-ask-is-met",
        ),
        pytest.param([judged(), crossing_turn("unmet"), judged()], False, id="ask-never-met"),
        # The moved-back exception a good that needs the ask met has is not this entry's: its
        # crossing needs what the ask's meeting brings, on its own turn.
        pytest.param(
            [judged(), crossing_turn("unmet"), judged(LULLED, "idris", ask="met")], False,
            id="before-a-picked-last-turn-whose-ask-is-met",
        ),
    ],
)
def test_a_grave_pick_that_needs_the_ask_met_stands_only_on_a_turn_whose_ask_is_met(
    turns: list[dict[str, Any]], stands: bool
) -> None:
    result, corrections, episode = clamped(GRAVE_NEEDS_THE_ASK, *turns)
    assert result[1] == ((TAKEN, "idris") if stands else (None, None))
    assert corrections == ([] if stands else [("invalid_consequence", at(1))])
    assert members_lost(GRAVE_NEEDS_THE_ASK, episode) == (("idris",) if stands else ())


def test_a_grave_lost_takes_a_member_without_a_wound_to_lost() -> None:
    _, corrections, episode = clamped(PAIR, judged(), judged(), grave(TAKEN, "tariq"))
    assert corrections == []
    assert members_lost(PAIR, episode) == ("tariq",)


def test_a_dropped_pick_never_counts_as_picked() -> None:
    result, corrections, _ = clamped(
        PAIR, judged(TAKEN, "idris"), grave(TAKEN, "idris"), judged()
    )
    assert result == [(None, None), (TAKEN, "idris"), (None, None)]
    assert corrections == [("grave_without_cause", at(0))]


@pytest.mark.parametrize(
    "turns",
    [
        # Idris's bad wound fills his per-member cap; his grave wound stands past it. Tariq's
        # bad wound is then the crew's second, since the grave wound does not count.
        pytest.param(
            [judged(CUT, "idris"), grave(BURIED, "idris"), judged(DEBT, "tariq")],
            id="past-the-member-cap-and-uncounted-by-the-crew-cap",
        ),
        # Two bad wounds fill the crew cap; a grave wound on a third member stands past it.
        pytest.param(
            [judged(CUT, "idris"), judged(DEBT, "tariq"), grave(BURIED, "nadira")],
            id="past-the-crew-cap",
        ),
    ],
)
def test_a_grave_wound_is_outside_both_wound_caps(turns: list[dict[str, Any]]) -> None:
    result, corrections, _ = clamped(TRIO_RUNNING, *turns)
    assert result == [(turn["consequence"], turn["target"]) for turn in turns]
    assert corrections == []


# --- the wound caps -------------------------------------------------------------------------------


def test_with_two_forward_each_member_takes_at_most_one_new_bad_wound() -> None:
    result, corrections, _ = clamped(
        PAIR, judged(CUT, "idris"), judged(DEBT, "idris"), judged(TOUCH, "tariq")
    )
    assert result == [(CUT, "idris"), (None, None), (TOUCH, "tariq")]
    assert corrections == [("wound_cap", at(1))]


def test_a_lone_member_has_no_per_member_cap() -> None:
    result, corrections, _ = clamped(LONE, judged(CUT, "tariq"), judged(DEBT, "tariq"), judged())
    assert result == [(CUT, "tariq"), (DEBT, "tariq"), (None, None)]
    assert corrections == []


def test_the_crew_takes_at_most_two_new_bad_wounds_keeping_the_earliest() -> None:
    result, corrections, _ = clamped(
        TRIO, judged(CUT, "tariq"), judged(DEBT, "nadira"), judged(TOUCH, "idris")
    )
    assert result == [(CUT, "tariq"), (DEBT, "nadira"), (None, None)]
    assert corrections == [("wound_cap", at(2))]


def test_a_wound_dropped_by_a_cap_does_not_count_toward_lost() -> None:
    # Hasna holds one wound; the crew cap drops a second, so she walks on.
    _, corrections, episode = clamped(
        WITH_HASNA, judged(CUT, "idris"), judged(DEBT, "tariq"), judged(TOUCH, "hasna")
    )
    assert corrections == [("wound_cap", at(2))]
    assert members_lost(WITH_HASNA, episode) == ()


# --- once per encounter ---------------------------------------------------------------------------


def test_an_entry_picked_again_is_dropped() -> None:
    result, corrections, _ = clamped(PAIR, judged(DAY_LOST), judged(), judged(DAY_LOST))
    assert result == [(DAY_LOST, None), (None, None), (None, None)]
    assert corrections == [("invalid_consequence", at(2))]


def test_an_item_already_lost_is_not_lost_again() -> None:
    result, corrections, _ = clamped(
        PAIR,
        judged(SAND_TAKES, "blue-bead"),
        judged(WIND_TAKES, "blue-bead"),
        judged(),
    )
    assert result == [(SAND_TAKES, "blue-bead"), (None, None), (None, None)]
    assert corrections == [("invalid_consequence", at(1))]


@pytest.mark.parametrize(
    ("encounter", "turns", "dropped"),
    [
        # Taken by the grave pick in turn 1, so turn 2's wound cannot fall on Tariq.
        pytest.param(
            PAIR,
            [grave(TAKEN, "tariq"), judged(CUT, "tariq"), judged(LULLED, "idris")],
            1,
            id="taken",
        ),
        # Hasna's held wound and the grave wound of turn 1 reach the limit.
        pytest.param(
            WITH_HASNA_RUNNING,
            [grave(BURIED, "hasna"), judged(CUT, "hasna"), judged(DEBT, "idris")],
            1,
            id="a-held-wound-and-a-new-one",
        ),
        # Alone, Tariq takes two new wounds and is Lost after turn 2.
        pytest.param(
            LONE,
            [judged(CUT, "tariq"), judged(DEBT, "tariq"), judged(TOUCH, "tariq")],
            2,
            id="two-new-wounds",
        ),
    ],
)
def test_a_pick_on_a_member_lost_in_an_earlier_turn_is_dropped(
    encounter: Encounter, turns: list[dict[str, Any]], dropped: int
) -> None:
    result, corrections, _ = clamped(encounter, *turns)
    expected = [(turn["consequence"], turn["target"]) for turn in turns]
    expected[dropped] = (None, None)
    assert result == expected
    assert corrections == [("invalid_consequence", at(dropped))]


@pytest.mark.parametrize(
    ("encounter", "turns"),
    [
        # Alone, Tariq has no per-member cap, and one new wound leaves him short of Lost.
        pytest.param(
            LONE, [judged(CUT, "tariq"), judged(SCRAPE, "tariq"), judged()], id="bad-then-bad"
        ),
        # A grave wound is outside the caps, so only the card already taken stops it.
        pytest.param(
            PAIR_RUNNING,
            [judged(LEG_CAUGHT, "idris"), grave(BURIED, "idris"), judged()],
            id="bad-then-grave",
        ),
    ],
)
def test_a_wound_card_a_member_took_in_an_earlier_turn_is_not_laid_on_them_again(
    encounter: Encounter, turns: list[dict[str, Any]]
) -> None:
    result, corrections, episode = clamped(encounter, *turns)
    assert result == [(turns[0]["consequence"], turns[0]["target"]), (None, None), (None, None)]
    assert corrections == [("invalid_consequence", at(1))]
    assert members_lost(encounter, episode) == ()


def test_a_wound_card_one_member_took_may_still_be_laid_on_another() -> None:
    result, corrections, _ = clamped(PAIR, judged(CUT, "idris"), judged(SCRAPE, "tariq"), judged())
    assert result == [(CUT, "idris"), (SCRAPE, "tariq"), (None, None)]
    assert corrections == []


# --- a rest makes a Spent member fresh at once ----------------------------------------------------


def spent_fired(member: str = "idris", *, crosses_forbids: bool = False) -> dict[str, Any]:
    return liability(member, "spent", crosses_forbids=crosses_forbids)


def fired_sources(episode: Episode) -> list[list[tuple[str, str]]]:
    return [
        [(liability.member, liability.source) for liability in turn.fired]
        for turn in episode.judgement.turns
    ]


def test_spent_after_a_rest_on_its_member_is_dropped_but_not_in_the_rests_own_turn() -> None:
    work_song = liability("idris", "idris-work-song", crosses_forbids=False)
    _, corrections, episode = clamped(
        PAIR,
        judged(LULLED, "idris", fired=[spent_fired()]),
        judged(fired=[spent_fired(), work_song]),
        judged(fired=[spent_fired()]),
    )
    assert fired_sources(episode) == [
        [("idris", "spent")],
        [("idris", "idris-work-song")],
        [],
    ]
    # A Spent the story kept after the rest ended it is a stale one, counted apart from the
    # inventions: the 17:01 luna-low run's three such drops moved no pick.
    assert corrections == [
        ("stale_spent", "judgement.turns[1].fired[0]"),
        ("stale_spent", "judgement.turns[2].fired[0]"),
    ]


def test_spent_still_fires_after_a_rest_the_server_dropped() -> None:
    # Idris and Nadira both arrive Spent; the rest is kept for Idris in turn 1, so its second
    # pick, for Nadira, is dropped and leaves her Spent.
    _, corrections, episode = clamped(
        TRIO,
        judged(LULLED, "idris"),
        judged(LULLED, "nadira"),
        judged(fired=[spent_fired("nadira")]),
    )
    assert fired_sources(episode)[2] == [("nadira", "spent")]
    assert corrections == [("invalid_consequence", at(1))]


def test_a_second_rest_on_a_member_already_fresh_is_dropped() -> None:
    result, corrections, _ = clamped(
        PAIR, judged(LULLED, "idris"), judged(DOZE, "idris"), judged()
    )
    assert result == [(LULLED, "idris"), (None, None), (None, None)]
    assert corrections == [("invalid_consequence", at(1))]


def test_spent_after_a_rest_cannot_bring_a_grave_consequence() -> None:
    result, corrections, _ = clamped(
        PAIR,
        judged(LULLED, "idris"),
        judged(TAKEN, "idris", fired=[spent_fired(crosses_forbids=True)]),
        judged(),
    )
    assert result == [(LULLED, "idris"), (None, None), (None, None)]
    assert corrections == [
        ("grave_without_cause", at(1)),
        ("stale_spent", "judgement.turns[1].fired[0]"),
    ]


# --- who is Lost ----------------------------------------------------------------------------------


def test_a_held_wound_and_a_new_one_make_a_member_lost() -> None:
    _, _, episode = clamped(WITH_HASNA, judged(), judged(CUT, "hasna"), judged())
    assert members_lost(WITH_HASNA, episode) == ("hasna",)


def test_one_held_wound_alone_does_not_make_a_member_lost() -> None:
    assert members_lost(WITH_HASNA, make_episode()) == ()


def test_scars_and_lost_items_never_count_toward_lost() -> None:
    # Tariq carries a scar; with one new wound and his item lost he still walks.
    _, _, episode = clamped(PAIR, judged(CUT, "tariq"), judged(SAND_TAKES, "salt-cake"), judged())
    assert members_lost(PAIR, episode) == ()


def test_the_lost_come_in_roster_order() -> None:
    _, corrections, episode = clamped(
        WITH_HASNA, grave(TAKEN, "tariq"), judged(), judged(CUT, "hasna")
    )
    assert corrections == []
    assert members_lost(WITH_HASNA, episode) == ("hasna", "tariq")


# --- the consequences that stand ------------------------------------------------------------------


def test_the_consequences_that_stand_come_in_turn_order_with_their_targets() -> None:
    _, _, episode = clamped(
        PAIR, judged(LULLED, "idris"), judged(TAKEN, "tariq"), judged(DAY_LOST)
    )
    # The grave pick without a cause was dropped, so it is not applied.
    assert applied_consequences(PAIR, episode) == (
        AppliedConsequence(turn=1, entry=CONTENT.consequences[LULLED], target="idris"),
        AppliedConsequence(turn=3, entry=CONTENT.consequences[DAY_LOST], target=None),
    )


def test_a_pick_off_the_list_is_refused_until_enforce_has_run() -> None:
    episode = make_episode([judged("no-such-entry"), judged(), judged()])
    with pytest.raises(ValueError, match="no-such-entry"):
        clamp_consequences(episode, PAIR)
