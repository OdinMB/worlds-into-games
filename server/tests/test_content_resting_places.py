"""The shipped resting places keep what a run relies on: some place treats wounds, so the roll can
always give a road one (ADR-0032); every rite and custom is taught at two places at least, and
every item the game holds can be gained at one (the owner's decisions, 2026-11-28)."""

from collections import defaultdict

from narrative_rogue.content.models import LearnEffect, TendEffect, TradeEffect
from tests.run_support import shipped_content

CONTENT = shipped_content()


def _offered_at() -> dict[str, set[str]]:
    """Each item a trade gains and each rite or custom a learn teaches, with the places offering it
    (a place teaching a piece in two of its actions counts once)."""
    where: dict[str, set[str]] = defaultdict(set)
    for place in CONTENT.resting_places.values():
        for action in place.actions:
            match action.effect:
                case TradeEffect(gains=pieces) | LearnEffect(teaches=pieces):
                    for piece in pieces:
                        where[piece].add(place.id)
                case _:
                    pass
    return where


def test_some_resting_place_treats_wounds_so_every_road_can_draw_one():
    tending = [
        place.id
        for place in CONTENT.resting_places.values()
        if any(isinstance(action.effect, TendEffect) for action in place.actions)
    ]
    assert tending


def test_every_rite_and_custom_is_taught_at_two_places_at_least():
    where = _offered_at()
    short = {
        piece: sorted(where[piece])
        for piece in [*CONTENT.rites, *CONTENT.customs]
        if len(where[piece]) < 2
    }
    assert short == {}


def test_every_item_can_be_gained_at_a_resting_place():
    where = _offered_at()
    assert [item for item in CONTENT.items if not where[item]] == []
