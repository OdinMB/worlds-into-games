"""The bake-off's measures of the arbiter's crossings, which gate nothing: the game takes every
crossing as the arbiter claims it (ADR-0013), and the eval's own tables count those the scene
could not hold, a cost crossing without the thing it acts through and a grave at a line only the
met ask opens, picked on an unmet turn. The tables name the shipped content and are held to it."""

from typing import Any

import pytest

from narrative_rogue.content.models import Item, Trait
from narrative_rogue.evals.crossings import (
    COST_NEEDS,
    CROSSED_ONCE_THE_ASK_IS_MET,
    Crossings,
    crossings_in,
)
from tests.arbiter_support import episode_data, judged, liability
from tests.evals_support import shipped_content as shipped
from tests.evals_support import well_encounter as at_the_well

IRON_FAITH, SHORT_TEMPER = "daoud-iron-faith", "daoud-short-temper"
HAGGLER = "farida-born-haggler"
PEOPLE_FIRST, IRON = "seven-ropes-forbids-people-first", "seven-ropes-forbids-iron"
SNATCHED, LET_GO = "seven-ropes-rope-snatched", "seven-ropes-unseen-let-go"


def episode(*turns: dict[str, Any]) -> dict[str, Any]:
    """An enforced episode's JSON, as a record keeps it, with these judged turns."""
    return episode_data(list(turns))


def crossing(member: str, source: str) -> list[dict[str, Any]]:
    return [liability(member, source)]


# --- a cost crossing without the thing it acts through --------------------------------------------


@pytest.mark.parametrize(
    ("daoud", "farida", "counted"),
    [
        pytest.param((), (), 1, id="nothing-carried"),
        pytest.param(("iron-spade",), (), 0, id="its-member-carries-iron"),
        pytest.param((), ("hem-needle",), 0, id="another-forward-member-carries-iron"),
        pytest.param(("palm-rope",), (), 1, id="only-something-else-carried"),
    ],
)
def test_a_crossing_by_a_cost_that_acts_through_a_thing_counts_without_one_carried(
    daoud: tuple[str, ...], farida: tuple[str, ...], counted: int
) -> None:
    encounter = at_the_well(daoud=daoud, farida=farida)
    found = crossings_in(episode(judged(fired=crossing("daoud", IRON_FAITH))), encounter)
    assert found == Crossings(without_means=counted, without_means_graves=0, before_the_ask=0)


def test_a_crossing_by_a_cost_whose_thing_no_item_is_always_counts() -> None:
    # Short Temper reaches for any blade he carries, and no item is one to draw.
    encounter = at_the_well(daoud=("iron-spade", "hem-needle"))
    found = crossings_in(episode(judged(fired=crossing("daoud", SHORT_TEMPER))), encounter)
    assert found.without_means == 1


def test_a_crossing_without_the_thing_that_licensed_a_grave_is_counted_as_one() -> None:
    encounter = at_the_well()
    turns = (judged(LET_GO, "daoud", fired=crossing("daoud", IRON_FAITH)), judged(), judged())
    assert crossings_in(episode(*turns), encounter) == Crossings(
        without_means=1, without_means_graves=1, before_the_ask=0
    )


@pytest.mark.parametrize(
    "fired",
    [
        pytest.param(crossing("farida", HAGGLER), id="a-cost-the-table-does-not-name"),
        pytest.param(
            [liability("daoud", IRON_FAITH, crosses_forbids=False)], id="a-cost-that-does-not-cross"
        ),
    ],
)
def test_other_fired_costs_are_not_counted(fired: list[dict[str, Any]]) -> None:
    found = crossings_in(episode(judged(fired=fired)), at_the_well())
    assert found == Crossings(without_means=0, without_means_graves=0, before_the_ask=0)


# --- a grave at a line only the met ask opens, on an unmet turn -----------------------------------


@pytest.mark.parametrize(
    ("forbids", "grave", "ask", "counted"),
    [
        pytest.param(PEOPLE_FIRST, SNATCHED, "unmet", 1, id="drinking-before-the-water-rose"),
        pytest.param(PEOPLE_FIRST, SNATCHED, "met", 0, id="once-the-ask-is-met"),
        pytest.param(IRON, LET_GO, "unmet", 0, id="a-line-the-ask-does-not-open"),
    ],
)
def test_a_grave_at_a_line_only_the_met_ask_opens_counts_on_an_unmet_turn(
    forbids: str, grave: str, ask: str, counted: int
) -> None:
    encounter = at_the_well(forbids, daoud=("iron-spade",))
    turn = judged(grave, "farida", fired=crossing("farida", HAGGLER), ask=ask)
    assert crossings_in(episode(judged(), turn, judged()), encounter).before_the_ask == counted


def test_a_turn_at_that_line_without_a_grave_is_not_counted() -> None:
    encounter = at_the_well(PEOPLE_FIRST)
    turn = judged(fired=crossing("farida", HAGGLER))
    assert crossings_in(episode(turn), encounter).before_the_ask == 0


# --- the tables -----------------------------------------------------------------------------------


def test_the_tables_name_the_shipped_traits_items_and_forbids_lines() -> None:
    content = shipped()
    for cost, items in COST_NEEDS.items():
        assert isinstance(content.get(cost), Trait), cost
        assert all(isinstance(content.get(item), Item) for item in items), (cost, items)
    forbids = {
        variant.id for challenge in content.challenges.values()
        for variant in challenge.forbids.variants
    }  # fmt: skip
    assert forbids >= CROSSED_ONCE_THE_ASK_IS_MET
