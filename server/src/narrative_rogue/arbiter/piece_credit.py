"""Decides which committed piece each id an episode names as a piece stands for, in its judgement's
pieces or a beat's lights, and keeps one entry per piece.

A committed piece stands as named. A forward member's own trait, scar or held wound card is no
piece, but no invention either: it is part of what the member brought. Held by exactly one
forward member, it is credited to that member; held by several, it names no one member and is
dropped. Both are `liability_as_piece`, which gate 5 does not count. Any other id is dropped as
`invented_reference`.

After crediting, each piece keeps one entry: its first preferred one (for an assessment, its first
decisive one, so the reveal page keeps its decisive piece), else its first. Every other entry for
the piece is dropped, as `liability_as_piece` if it was credited and as `shape` if it was named
directly. Each entry gets one correction at most, and the kept entries keep their order.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from narrative_rogue.arbiter.corrections import Correction, CorrectionKind
from narrative_rogue.arbiter.encounter import Encounter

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
                    "liability_as_piece",
                    where,
                    f"merged: {entry.id!r} is credited to {piece!r}, who is {what} at {kept}",
                )
            credits.append(Credit(None, change))
            continue
        change = Correction(resolved.kind, where, resolved.detail) if resolved.kind else None
        credits.append(Credit(piece, change))
    return tuple(credits)


def _stands_for(named: str, encounter: Encounter) -> _StandsFor:
    """The id itself if it is committed, else the one forward member who holds it, else none."""
    if named in encounter.committed_piece_ids:
        return _StandsFor(named)
    holders = encounter.holders_of(named)
    if len(holders) == 1:
        member = holders[0]
        return _StandsFor(
            member, "liability_as_piece", f"credited to {member!r}: {named!r} is their own"
        )
    if holders:
        return _StandsFor(
            None,
            "liability_as_piece",
            f"dropped: {named!r} is held by {', '.join(map(repr, holders))}, so it names no "
            f"one member",
        )
    return _StandsFor(None, "invented_reference", f"dropped: {named!r} is not committed")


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
