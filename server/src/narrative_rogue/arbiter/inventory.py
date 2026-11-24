"""What an encounter takes out of the crew's inventory.

Items are the game's only currency, and an item leaves the loadout two ways: an `item-lost`
consequence that stands (a bad consequence), or the arbiter's `spent_on_ask`, an item handed over
or used up to meet what the threshold asks (spent, never a bad consequence: `targets_for` leaves
it out of what an `item-lost` may fall on). Like `consequences.members_lost`, this reads the
episode after `enforce`, so a pick the server dropped never takes its item.
"""

from narrative_rogue.arbiter.consequences import applied_consequences
from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.episode import Episode

__all__ = ["items_gone"]


def items_gone(encounter: Encounter, episode: Episode) -> tuple[str, ...]:
    """Every carried item that leaves the loadout in this encounter, lost by a consequence or
    spent on the ask, each once, in loadout order (forward members in order, then their items in
    order). Pass the enforced and clamped episode."""
    lost = {
        applied.target
        for applied in applied_consequences(encounter, episode)
        if applied.entry.effect == "item-lost"
    }
    gone = lost | set(episode.judgement.spent_on_ask)
    return tuple(
        item.id for member in encounter.forward for item in member.items if item.id in gone
    )
