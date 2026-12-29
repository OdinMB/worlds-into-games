"""Whether an invention the server dropped changed what the encounter gave or took.

The owner tolerates an invented detail only where it fails gracefully: the server drops it and it
changes no gain or loss; an invention that changed one is not tolerated (concept/decisions.md,
"Invented details tolerated"; ADR-0014). Whether a drop changed one is judged where
`arbiter.enforce` makes it, by asking the server's own rules twice: for the outcome of the episode
as repaired, and for the outcome of the same episode with the one dropped detail put back. The
outcome is what the player is shown: each pick that stands with its turn and target
(`arbiter.consequences`), who is Lost, and which carried items leave the loadout
(`arbiter.inventory`). The drop changed the outcome when the two differ.

Those rules read a turn's fired costs, its ask and its pick, and the items spent on the ask: the
judgement alone, so a drop's effect is known once the judgement is, before its story is written
(`arbiter.live_episode`). Of what enforce drops as invented, only a fired cost and an item spent
on the ask can be put back (`fired_put_back`, `spent_put_back`); a drop anywhere else (a beat or
its item, target or close-up, an assessed, acted or lit piece, a debrief line) is story the rules
never read, so it changes nothing, and enforce gives it nothing to put back.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace

from worlds_into_games.arbiter.consequences import (
    applied_from_judgement,
    clamp_judgement,
    members_lost_by_judgement,
)
from worlds_into_games.arbiter.corrections import INVENTIONS, Correction
from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.arbiter.episode import FiredLiability, Judgement
from worlds_into_games.arbiter.inventory import items_gone_by_judgement

__all__ = ["Outcome", "PutBack", "fired_put_back", "outcome_of", "spent_put_back", "with_effects"]

# Puts one dropped detail back into the judgement as enforce repaired it.
type PutBack = Callable[[Judgement], Judgement]


@dataclass(frozen=True)
class Outcome:
    """What an encounter gave and took, as the player sees it: each pick that stands as (turn,
    entry id, target), in turn order; who is Lost; and which carried items leave the loadout."""

    picks: tuple[tuple[int, str, str | None], ...]
    lost: tuple[str, ...]
    gone: tuple[str, ...]


def outcome_of(judgement: Judgement, encounter: Encounter) -> Outcome:
    """The outcome of a judgement after enforce's reference checks, with the consequence rules
    applied to it."""
    clamped, _ = clamp_judgement(judgement, encounter)
    return Outcome(
        picks=tuple(
            (applied.turn, applied.entry.id, applied.target)
            for applied in applied_from_judgement(encounter, clamped)
        ),
        lost=members_lost_by_judgement(encounter, clamped),
        gone=items_gone_by_judgement(encounter, clamped),
    )


def fired_put_back(turn: int, liability: FiredLiability) -> PutBack:
    """Puts a dropped fired cost back among turn `turn`'s (from 0)."""

    def put_back(judgement: Judgement) -> Judgement:
        turns = list(judgement.turns)
        turns[turn] = turns[turn].model_copy(update={"fired": (*turns[turn].fired, liability)})
        return judgement.model_copy(update={"turns": tuple(turns)})

    return put_back


def spent_put_back(item: str) -> PutBack:
    """Puts a dropped item back among those spent on the ask."""

    def put_back(judgement: Judgement) -> Judgement:
        return judgement.model_copy(update={"spent_on_ask": (*judgement.spent_on_ask, item)})

    return put_back


def with_effects(
    corrections: Sequence[Correction],
    put_backs: Mapping[int, PutBack],
    repaired: Judgement,
    encounter: Encounter,
) -> tuple[Correction, ...]:
    """The corrections in order, each invention given whether its drop changed the outcome: the
    one at position `n` by putting `put_backs[n]` back into `repaired`; one with nothing to put
    back changed nothing. Every other correction is returned as it is."""
    unchanged: Outcome | None = None
    judged: list[Correction] = []
    for position, correction in enumerate(corrections):
        if correction.kind not in INVENTIONS:
            judged.append(correction)
            continue
        put_back = put_backs.get(position)
        moved = False
        if put_back is not None:
            unchanged = unchanged or outcome_of(repaired, encounter)
            moved = outcome_of(put_back(repaired), encounter) != unchanged
        judged.append(replace(correction, moved_outcome=moved))
    return tuple(judged)
