"""One change the server made to an episode, recorded so the bake-off and the game can see it.

Shared by `arbiter.enforce` (references, pictures, shape), `arbiter.piece_credit` (what an id
named as a piece stands for) and `arbiter.harm` (budget, caps, catastrophe), so none imports
another's internals.
"""

from dataclasses import dataclass
from typing import Literal

CorrectionKind = Literal[
    # enforce
    "invented_reference",
    "invented_liability",
    "liability_as_piece",
    "invalid_consequence",
    "bad_picture",
    "shape",
    # harm
    "catastrophe_downgraded",
    "harm_over_budget",
    "wound_cap",
]


@dataclass(frozen=True)
class Correction:
    """What kind of change, where, and what was done.

    `where` is a path into the episode as the step that made the change received it, for
    example `judgement.turns[1].consequences[0]` or `turns[2].beats[4].pictures[1]`.
    """

    kind: CorrectionKind
    where: str
    detail: str
