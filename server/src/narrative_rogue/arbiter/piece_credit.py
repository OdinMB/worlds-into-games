"""Decides which committed piece each id an episode names as a piece stands for, in its judgement's
pieces, a turn's acted or a beat's lights, and keeps one entry per piece.

A committed piece stands as named. Every other id is read as the first of these that fits it:

- the challenge (by its id or in its picture's form) or `crew`: an actor, not a piece, so it is
  dropped as `misplaced_id`;
- `spent`: the state of the one forward member who arrived Spent, credited to them; with none or
  several Spent, it names no one member and is dropped;
- a forward member's own trait, scar or held wound card, held by exactly one forward member:
  credited to that member; held by several, it names no one member and is dropped;
- such an id shortened (`arbiter.near_ids`), matching exactly one forward member's: credited to
  that member;
- a committed piece in the wrong form, by its picture's id or as a forward member's id joined to
  an item they carry (`arbiter.near_ids.misplaced_piece`): a real id, dropped as `misplaced_id`
  (ADR-0015).

Spent and a liability, whole or shortened, are no piece but no invention either, since they are
part of what the member brought: `liability_as_piece`. Gate 5 counts neither that nor
`misplaced_id`. Any other id is dropped as `invented_reference`.

After crediting, each piece keeps one entry: its first preferred one (for an assessment, its first
decisive one, so the reveal page keeps its decisive piece), else its first. Every other entry for
the piece is dropped, as `liability_merged` if it was credited and as `shape` if it was named
directly. A merge is the model naming a member and then that member's trait beside them, its
habit in most episodes, so it repairs nothing and the bake-off counts it apart. Each entry gets
one correction at most, and the kept entries keep their order.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from narrative_rogue.arbiter.corrections import Correction, CorrectionKind
from narrative_rogue.arbiter.encounter import CREW_ACTOR, SPENT, Encounter
from narrative_rogue.arbiter.near_ids import (
    challenge_in_picture_form,
    misplaced_piece,
    shortened_liability,
)

__all__ = ["Credit", "Named", "credit_pieces"]


@dataclass(frozen=True)
class Named:
    """One entry as the model sent it: the id it names, and whether it is the kind of entry its
    piece should keep over the others."""

    id: str
    preferred: bool = False


@dataclass(frozen=True)
class Credit:
    """What becomes of one entry: the piece it is kept as (None: dropped), and the change recorded
    for it (None: kept as named)."""

    piece: str | None
    correction: Correction | None


@dataclass(frozen=True)
class _StandsFor:
    """The committed piece a named id stands for (None: none), and the change if it was not named
    as itself."""

    piece: str | None
    kind: CorrectionKind | None = None
    detail: str = ""


def credit_pieces(
    named: Sequence[Named], path: str, what: str, encounter: Encounter
) -> tuple[Credit, ...]:
    """What becomes of each entry of the list at `path`, in order. `what` says how a kept entry
    uses its piece (`assessed`, `lit`), for the detail of a dropped duplicate."""
    stands_for = [_stands_for(entry.id, encounter) for entry in named]
    keeps = _kept_positions(named, stands_for)
    credits: list[Credit] = []
    for position, (entry, resolved) in enumerate(zip(named, stands_for, strict=True)):
        where = f"{path}[{position}]"
        piece = resolved.piece
        if piece is not None and keeps[piece] != position:
            kept = f"{path}[{keeps[piece]}]"
            if resolved.kind is None:
                change = Correction("shape", where, f"trimmed: {piece!r} is {what} at {kept}")
            else:
                change = Correction(
                    "liability_merged",
                    where,
                    f"merged: {entry.id!r} is credited to {piece!r}, who is {what} at {kept}",
                )
            credits.append(Credit(None, change))
            continue
        change = Correction(resolved.kind, where, resolved.detail) if resolved.kind else None
        credits.append(Credit(piece, change))
    return tuple(credits)


# --- what a named id stands for -------------------------------------------------------------------

type _Reading = Callable[[str, Encounter], _StandsFor | None]


def _stands_for(named: str, encounter: Encounter) -> _StandsFor:
    """The id itself if it is committed, else the first reading that fits it, else none."""
    if named in encounter.committed_piece_ids:
        return _StandsFor(named)
    for reading in _READINGS:
        resolved = reading(named, encounter)
        if resolved is not None:
            return resolved
    return _StandsFor(None, "invented_reference", f"dropped: {named!r} is not committed")


def _as_an_actor(named: str, encounter: Encounter) -> _StandsFor | None:
    """The challenge or the crew: an actor in a beat, never a committed piece."""
    actor = named in (CREW_ACTOR, encounter.challenge.id) or challenge_in_picture_form(
        named, encounter
    )
    if not actor:
        return None
    return _StandsFor(None, "misplaced_id", f"dropped: {named!r} is an actor, not a piece")


def _as_spent(named: str, encounter: Encounter) -> _StandsFor | None:
    """Spent, the state of whoever arrived Spent; with nobody Spent it names nothing, an
    invention as a fired `spent` would be."""
    if named != SPENT:
        return None
    spent = tuple(member.id for member in encounter.forward if member.spent)
    if not spent:
        return _StandsFor(
            None, "invented_reference", f"dropped: no forward member arrived Spent for {named!r}"
        )
    return _one_members(named, spent, "arrived Spent")


def _as_held(named: str, encounter: Encounter) -> _StandsFor | None:
    """A trait, scar or wound card some forward member holds."""
    holders = encounter.holders_of(named)
    return _one_members(named, holders, "hold it") if holders else None


def _as_shortened(named: str, encounter: Encounter) -> _StandsFor | None:
    """One forward member's trait, scar or held wound card, shortened."""
    match = shortened_liability(named, encounter)
    if match is None:
        return None
    member, liability = match
    return _StandsFor(
        member, "liability_as_piece", f"credited to {member!r}: {named!r} shortens {liability!r}"
    )


def _as_misplaced(named: str, encounter: Encounter) -> _StandsFor | None:
    """A committed piece named in the wrong form: a real id, dropped as before, but no invention."""
    piece = misplaced_piece(named, encounter)
    if piece is None:
        return None
    return _StandsFor(
        None, "misplaced_id", f"dropped: {named!r} names {piece!r} in the wrong form, not its id"
    )


def _one_members(named: str, members: Sequence[str], how: str) -> _StandsFor:
    """Credited to the one member in `members`, or dropped when there are none or several."""
    if len(members) == 1:
        member = members[0]
        return _StandsFor(
            member, "liability_as_piece", f"credited to {member!r}: {named!r} is their own"
        )
    who = ", ".join(map(repr, members)) or "no forward member"
    return _StandsFor(
        None,
        "liability_as_piece",
        f"dropped: {who} {how}, so {named!r} names no one member",
    )


# In order: the first that fits an id that is no committed piece decides what it stands for.
_READINGS: tuple[_Reading, ...] = (
    _as_an_actor,
    _as_spent,
    _as_held,
    _as_shortened,
    _as_misplaced,
)


def _kept_positions(named: Sequence[Named], stands_for: Sequence[_StandsFor]) -> dict[str, int]:
    """For each piece, the position of the entry it keeps: its first preferred one, else its
    first."""
    first: dict[str, int] = {}
    preferred: dict[str, int] = {}
    for position, (entry, resolved) in enumerate(zip(named, stands_for, strict=True)):
        if resolved.piece is None:
            continue
        first.setdefault(resolved.piece, position)
        if entry.preferred:
            preferred.setdefault(resolved.piece, position)
    return first | preferred
