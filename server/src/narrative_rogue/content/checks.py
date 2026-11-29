"""The rules a setting keeps as a whole: one id space across every kind, unique picture ids, every
reference landing on a piece of the kind it names (a crew member's starting item and a resting
place's trade on items, its learn on rites or customs), and each challenge's condition notes
matching the setting's conditions one to one."""

import re
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass

from narrative_rogue.content.library import Entry, extend_path, picture_of
from narrative_rogue.content.models import (
    Challenge,
    Condition,
    ConsequenceEntry,
    CrewMember,
    Custom,
    Hook,
    Item,
    LearnEffect,
    Piece,
    RestAction,
    Rite,
    Rumour,
    Tie,
    TradeEffect,
    Trait,
    Variant,
    Vignette,
    WoundCard,
)

# What each kind of hook requirement must name.
_REQUIRED_KIND: dict[str, type[Piece]] = {"trait": Trait, "item": Item, "wound": WoundCard}


@dataclass(frozen=True)
class Problem:
    """One thing wrong with a setting: the file (relative to the setting folder), the path inside
    it ('' for the whole file), and what is wrong."""

    file: str
    path: str
    message: str

    def __str__(self) -> str:
        return f"{_place(self.file, self.path)}: {self.message}"


def find_problems(entries: Sequence[Entry]) -> list[Problem]:
    """Every whole-setting problem among the entries of a setting whose files all have their
    shape. An id used twice is reported where it is used again, naming where it was first."""
    first_by_id: dict[str, Entry] = {}
    for entry in entries:
        first_by_id.setdefault(entry.piece.id, entry)
    return [
        *_reused_ids(entries),
        *_reused_pictures(entries),
        *(problem for entry in entries for problem in _dangling_references(entry, first_by_id)),
        *_unmatched_condition_notes(entries),
    ]


def _reused_ids(entries: Sequence[Entry]) -> Iterator[Problem]:
    keyed = ((entry.piece.id, entry) for entry in entries)
    for piece_id, entry, first in _repeats(keyed):
        yield Problem(
            entry.file,
            extend_path(entry.path, "id"),
            f"{piece_id!r} is already the id of the {_kind(first.piece)} at "
            f"{_place(first.file, first.path)}; an id is unique across every kind of content",
        )


def _reused_pictures(entries: Sequence[Entry]) -> Iterator[Problem]:
    keyed = (
        (picture.id, entry)
        for entry in entries
        if (picture := picture_of(entry.piece)) is not None
    )
    for picture_id, entry, first in _repeats(keyed):
        yield Problem(
            entry.file,
            extend_path(entry.path, "picture", "id"),
            f"picture id {picture_id!r} is already used at {_place(first.file, first.path)}",
        )


def _repeats(keyed: Iterable[tuple[str, Entry]]) -> Iterator[tuple[str, Entry, Entry]]:
    """(key, entry, first entry with that key) for every entry whose key came up before."""
    first: dict[str, Entry] = {}
    for key, entry in keyed:
        if key in first:
            yield key, entry, first[key]
        else:
            first[key] = entry


def _unmatched_condition_notes(entries: Sequence[Entry]) -> Iterator[Problem]:
    """Per challenge, each condition of the setting it has no note for, and each note it keys by
    something that is no condition."""
    conditions = [entry.piece.id for entry in entries if isinstance(entry.piece, Condition)]
    for entry in entries:
        if not isinstance(entry.piece, Challenge):
            continue
        notes = entry.piece.condition_notes
        for condition_id in conditions:
            if condition_id not in notes:
                yield Problem(
                    entry.file,
                    extend_path(entry.path, "condition_notes"),
                    f"has no note for the condition {condition_id!r}; a challenge has one note "
                    f"per condition",
                )
        for key in notes:
            if key not in conditions:
                yield Problem(
                    entry.file,
                    extend_path(entry.path, "condition_notes", key),
                    f"{key!r} is not a condition, so it takes no note",
                )


def _dangling_references(entry: Entry, by_id: Mapping[str, Entry]) -> Iterator[Problem]:
    match entry.piece:
        case Hook(requirement="trait" | "item" | "wound" as requirement, required_id=str(target)):
            yield from _missing_requirement(entry, requirement, target, by_id)
        case Rumour(variant=target) | Vignette(variant=target):
            yield from _not_own_variant(entry, target, by_id)
        case CrewMember(starting_item=item, bonds=bonds, grudges=grudges):
            yield from _not_of_kind(entry, ("starting_item",), item, (Item,), by_id)
            yield from _ties_to_nobody(entry, "bonds", bonds, by_id)
            yield from _ties_to_nobody(entry, "grudges", grudges, by_id)
        case ConsequenceEntry(card=str(card)):
            yield from _card_out_of_reach(entry, card, by_id)
        case ConsequenceEntry(item=str(item)):
            yield from _not_of_kind(entry, ("item",), item, (Item,), by_id)
        case RestAction(effect=TradeEffect(gains=gains)):
            for index, item in enumerate(gains):
                yield from _not_of_kind(entry, ("effect", "gains", index), item, (Item,), by_id)
        case RestAction(effect=LearnEffect(teaches=teaches)):
            for index, piece in enumerate(teaches):
                place = ("effect", "teaches", index)
                yield from _not_of_kind(entry, place, piece, (Rite, Custom), by_id)
        case _:
            return


def _missing_requirement(
    entry: Entry, requirement: str, target: str, by_id: Mapping[str, Entry]
) -> Iterator[Problem]:
    wanted = _REQUIRED_KIND[requirement]
    found = by_id.get(target)
    if found is not None and isinstance(found.piece, wanted):
        return
    actually = (
        f"nothing has the id {target!r}"
        if found is None
        else f"{target!r} is the id of {_a(_kind(found.piece))}"
    )
    yield Problem(
        entry.file,
        extend_path(entry.path, "required_id"),
        f"the requirement {requirement!r} needs the id of {_a(_kind_name(wanted))}, "
        f"but {actually}",
    )


def _not_own_variant(entry: Entry, target: str, by_id: Mapping[str, Entry]) -> Iterator[Problem]:
    found = by_id.get(target)
    if found is not None and isinstance(found.piece, Variant) and found.owner == entry.owner:
        return
    yield Problem(
        entry.file,
        extend_path(entry.path, "variant"),
        f"{target!r} is not a variant of the challenge {entry.owner!r}",
    )


def _card_out_of_reach(entry: Entry, card: str, by_id: Mapping[str, Entry]) -> Iterator[Problem]:
    """A problem unless `card` is a generic wound card or one of the entry's challenge's own."""
    challenge = _challenge_of(entry, by_id)
    found = by_id.get(card)
    if (
        found is not None
        and isinstance(found.piece, WoundCard)
        and found.owner in (None, challenge)
    ):
        return
    yield Problem(
        entry.file,
        extend_path(entry.path, "card"),
        f"{card!r} is neither a generic wound card nor a wound card of the challenge {challenge!r}",
    )


def _challenge_of(entry: Entry, by_id: Mapping[str, Entry]) -> str | None:
    """The challenge a consequence entry belongs to: its owner, or, for an entry on a variant,
    the variant's owner."""
    owner = by_id.get(entry.owner) if entry.owner is not None else None
    if owner is not None and isinstance(owner.piece, Variant):
        return owner.owner
    return entry.owner


def _not_of_kind(
    entry: Entry,
    place: tuple[str | int, ...],
    target: str,
    kinds: tuple[type[Piece], ...],
    by_id: Mapping[str, Entry],
) -> Iterator[Problem]:
    """A problem at `place` inside the entry unless `target` is the id of one of `kinds`."""
    found = by_id.get(target)
    if found is not None and isinstance(found.piece, kinds):
        return
    wanted = " or ".join(_a(_kind_name(kind)) for kind in kinds)
    yield Problem(entry.file, extend_path(entry.path, *place), f"{target!r} is not {wanted}")


def _ties_to_nobody(
    entry: Entry, field: str, ties: Sequence[Tie], by_id: Mapping[str, Entry]
) -> Iterator[Problem]:
    for index, tie in enumerate(ties):
        found = by_id.get(tie.member)
        if found is None or not isinstance(found.piece, CrewMember):
            yield Problem(
                entry.file,
                extend_path(entry.path, field, index, "member"),
                f"{tie.member!r} is not a crew member",
            )


def _place(file: str, path: str) -> str:
    return f"{file} {path}" if path else file


def _kind(piece: Piece) -> str:
    return _kind_name(type(piece))


def _kind_name(kind: type[Piece]) -> str:
    """'WoundCard' as 'wound card'."""
    return re.sub(r"(?<!^)(?=[A-Z])", " ", kind.__name__).lower()


def _a(noun: str) -> str:
    return f"an {noun}" if noun[0] in "aeiou" else f"a {noun}"
