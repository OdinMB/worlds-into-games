"""One change the server made to an episode, recorded so the bake-off and the game can see it.

Shared by `arbiter.enforce` and `arbiter.enforce_story` (references, pictures, shape),
`arbiter.piece_credit` (what an id named as a piece stands for) and `arbiter.consequences` (fresh
at once, once per encounter, the grave rule, the wound caps), so none imports another's
internals.
"""

from dataclasses import dataclass
from typing import Literal

CorrectionKind = Literal[
    # enforce
    "invented_reference",
    "invented_liability",
    "liability_as_piece",
    # a member's own trait, scar, wound or Spent named beside the member, merged into the entry
    # the member keeps: bookkeeping, which the bake-off counts apart from every repair
    "liability_merged",
    "misplaced_id",
    "invalid_consequence",
    "bad_picture",
    "shape",
    # consequences, which also records `invalid_consequence` for a pick that breaks once per
    # encounter (an entry picked already, an item lost already, a second rest on a member already
    # fresh, a wound card laid twice on one member, a member Lost already)
    "grave_without_cause",
    "wound_cap",
    # a `spent` listed after a kept `rest` made its member fresh: a stale state, which the bake-off
    # counts apart from the inventions (ADR-0011)
    "stale_spent",
]

# The kinds that drop or clear something the arbiter invented: what the bake-off's gate 5 counts,
# and what the server judges for its effect on the outcome (`arbiter.dropped_effect`).
INVENTIONS: tuple[CorrectionKind, ...] = ("invented_reference", "invented_liability")


@dataclass(frozen=True)
class Correction:
    """What kind of change, where, and what was done.

    `where` is a path into the episode as the step that made the change received it, for
    example `judgement.turns[1].consequence` or `turns[2].beats[4].pictures[1]`.

    `moved_outcome`, for an invention (`INVENTIONS`), is whether its drop changed what the
    encounter gave or took: a pick that stands, who is Lost, an item that leaves the loadout. It
    is judged where the drop is made (`arbiter.dropped_effect`). None for every other kind.
    """

    kind: CorrectionKind
    where: str
    detail: str
    moved_outcome: bool | None = None
