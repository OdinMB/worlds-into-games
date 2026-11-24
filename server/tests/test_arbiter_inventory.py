"""What an encounter takes out of the crew's inventory: each item a consequence takes and each
item spent on the ask, once each, in loadout order; a wound takes no item."""

from narrative_rogue.arbiter.inventory import items_gone
from tests.arbiter_support import dune_encounter, item_lost, judged, make_episode, wound

# Forward in loadout order: Idris (carries the blue bead, then the iron needle), then Tariq
# (carries the salt cake).
PAIR = dune_encounter()


def test_an_item_lost_as_harm_leaves_the_loadout_and_a_wound_takes_no_item() -> None:
    episode = make_episode(
        [
            judged("setback", wound("idris", "cracked-hands"), item_lost("tariq", "salt-cake")),
            judged("mixed"),
            judged("mixed"),
        ]
    )
    assert items_gone(PAIR, episode) == ("salt-cake",)


def test_an_item_spent_on_the_ask_leaves_the_loadout() -> None:
    assert items_gone(PAIR, make_episode(spent=["iron-needle"])) == ("iron-needle",)


def test_each_item_goes_once_in_loadout_order() -> None:
    episode = make_episode(
        [
            judged("mixed", item_lost("tariq", "salt-cake")),
            judged("mixed"),
            judged("mixed", item_lost("idris", "iron-needle")),
        ],
        spent=["salt-cake", "blue-bead"],
    )
    assert items_gone(PAIR, episode) == ("blue-bead", "iron-needle", "salt-cake")


def test_a_consequence_takes_an_item_by_what_its_kind_takes_not_by_the_kinds_id() -> None:
    renamed = PAIR.model_copy(
        update={
            "consequence_kinds": tuple(
                kind.model_copy(update={"id": "left-behind"}) if kind.takes == "item" else kind
                for kind in PAIR.consequence_kinds
            )
        }
    )
    left_behind = {"kind": "left-behind", "member": "tariq", "card_or_item": "salt-cake"}
    episode = make_episode([judged("mixed", left_behind), judged("mixed"), judged("mixed")])
    assert items_gone(renamed, episode) == ("salt-cake",)
