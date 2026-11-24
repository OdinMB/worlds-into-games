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
"""

from narrative_rogue.arbiter.encounter import Encounter

__all__ = ["missing_means"]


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
