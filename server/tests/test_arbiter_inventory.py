"""What an encounter takes out of the crew's inventory: each item an `item-lost` consequence takes
and each item spent on the ask, once each, in loadout order; a wound takes no item."""

from tests.arbiter_support import assemble, broker_setup, judged, make_episode
from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.arbiter.inventory import items_gone

LONG_ROAD = "salt-pan-broker-long-road"  # item-lost
KNOTTED = "salt-pan-broker-knotted"  # a bad wound


def broker_carrying_three() -> Encounter:
    """The broker, forward in loadout order: Nadira (the brass scales, then the blue bead), then
    Hasna (the salt cake)."""
    data = broker_setup()
    data["loadout"]["forward"][0]["items"] = ["brass-scales", "blue-bead"]
    data["loadout"]["forward"][1]["items"] = ["salt-cake"]
    return assemble(data)


BROKER = broker_carrying_three()


def test_an_item_lost_leaves_the_loadout_and_a_wound_takes_no_item() -> None:
    episode = make_episode([judged(LONG_ROAD, "salt-cake"), judged(KNOTTED, "nadira"), judged()])
    assert items_gone(BROKER, episode) == ("salt-cake",)


def test_an_item_spent_on_the_ask_leaves_the_loadout() -> None:
    assert items_gone(BROKER, make_episode(spent=["blue-bead"])) == ("blue-bead",)


def test_lost_and_spent_items_go_together_in_loadout_order() -> None:
    episode = make_episode(
        [judged(LONG_ROAD, "salt-cake"), judged(), judged()], spent=["blue-bead", "brass-scales"]
    )
    assert items_gone(BROKER, episode) == ("brass-scales", "blue-bead", "salt-cake")
