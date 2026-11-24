"""Whether a fired cost had the thing it needs to cross what the challenge forbids.

Some costs act through a thing: Iron-Faith puts iron on whatever the unseen might touch. Such a
trait or scar names the items it acts through (`Trait.cost_needs`). Only what the forward members
carry is in the scene (the owner's "Only the loadout acts", concept/decisions.md), so without one
of those items carried by a forward member the cost may still fire, but cannot cross the forbids,
and so cannot license a grave pick. The 2026-11-24 15:33 luna-low run's one grave swing was a cost
crossing through a knife nobody carried; `arbiter.enforce` clears such a crossing as an
`invented_reference` (ADR-0008), and the grave rule then drops the pick it licensed.

A wound card has no such list, and `spent` needs nothing. The bake-off's fake arbiter asks here too
(`evals.fake_picks`), so that it never fires such a cost across the line.

Some lines can be crossed only with what meeting the ask brings: at Seven Ropes nobody can drink
before the camels until the well lets water rise. Such a forbids variant's grave entry needs the
ask met on its own turn (`ask: met-this-turn`), so a crossing on a turn whose ask is unmet went
through something the scene does not hold yet; the 17:01 luna-low run's one grave swing drank
from a full bucket its own episode denied. `arbiter.enforce` clears that crossing too (ADR-0010).
"""

from narrative_rogue.arbiter.encounter import Encounter

__all__ = ["crossing_needs_the_ask", "missing_means"]


def crossing_needs_the_ask(encounter: Encounter) -> bool:
    """Whether the rolled forbids line can be crossed only on a turn whose ask is met: its grave
    entry needs the ask met on its own turn."""
    return any(entry.ask == "met-this-turn" for entry in encounter.forbids.consequences)


def missing_means(member_id: str, source: str, encounter: Encounter) -> tuple[str, ...]:
    """The items a forward member's cost `source` acts through, when it needs one and no forward
    member carries any of them; empty when it needs none, one is carried, or the source is not
    that member's own trait or scar."""
    member = encounter.forward_member(member_id)
    if member is None:
        return ()
    traits = (*member.crew.traits, *member.scars)
    needs = next((trait.cost_needs for trait in traits if trait.id == source), ())
    if not needs or set(needs) & encounter.carried_item_ids:
        return ()
    return needs
