"""What an encounter takes out of the crew's inventory.

Items are the game's only currency, and an item leaves the loadout two ways: a consequence whose
kind takes an item (harm, counted by `arbiter.harm`), or the arbiter's `spent_on_ask`, an item
handed over or used up to meet what the threshold asks (never harm, never counted). Like
`harm.members_lost`, this reads the episode after `enforce`, so a consequence the clamp dropped
never takes its item.
"""

from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.episode import Episode

__all__ = ["items_gone"]


def items_gone(encounter: Encounter, episode: Episode) -> tuple[str, ...]:
    """Every carried item that leaves the loadout in this encounter, lost as harm or spent on
    the ask, each once, in loadout order (forward members in order, then their items in order).
    Pass the enforced and clamped episode."""
    judgement = episode.judgement
    taken = {
        consequence.card_or_item
        for turn in judgement.turns
        for consequence in turn.consequences
        if _takes_item(consequence.kind, encounter)
    }
    gone = taken | set(judgement.spent_on_ask)
    return tuple(
        item.id for member in encounter.forward for item in member.items if item.id in gone
    )


def _takes_item(kind_id: str, encounter: Encounter) -> bool:
    kind = encounter.consequence_kind(kind_id)
    return kind is not None and kind.takes == "item"
