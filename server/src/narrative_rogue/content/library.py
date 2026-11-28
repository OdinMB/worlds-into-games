"""Where every piece of a parsed setting sits, and `Content`: the lookups by id built over it."""

from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from types import MappingProxyType

from narrative_rogue.content.models import (
    Challenge,
    Clue,
    Condition,
    ConsequenceEntry,
    CrewMember,
    Custom,
    Hook,
    Item,
    MoodPlate,
    Picture,
    Piece,
    RestAction,
    RestingPlace,
    Rite,
    Rumour,
    Stance,
    Trait,
    Variant,
    Vignette,
    WoundCard,
)


def extend_path(path: str, *parts: str | int) -> str:
    """A path inside a file extended by field names and list indexes: `asks.variants[0].id`."""
    for part in parts:
        if isinstance(part, int):
            path += f"[{part}]"
        elif path:
            path += f".{part}"
        else:
            path = part
    return path


@dataclass(frozen=True)
class Entry:
    """One piece and where it sits: its file (relative to the setting folder, '/'-separated), its
    path inside that file ('' for the whole file), and the id of the piece it sits in, if any."""

    piece: Piece
    file: str
    path: str
    owner: str | None = None


def expand(roots: Iterable[Entry]) -> list[Entry]:
    """The given top-level entries and every piece nested in them, each right after its owner."""
    return [entry for root in roots for entry in _walk(root)]


def _walk(entry: Entry) -> Iterator[Entry]:
    yield entry
    for parts, inner in _inner_pieces(entry.piece):
        yield from _walk(Entry(inner, entry.file, extend_path(entry.path, *parts), entry.piece.id))


def _inner_pieces(piece: Piece) -> Iterator[tuple[tuple[str | int, ...], Piece]]:
    """The pieces with an id directly inside `piece`, each with its path relative to `piece`."""
    match piece:
        case Challenge():
            slots = {"asks": piece.asks, "forbids": piece.forbids, "third": piece.third}
            for name, slot in slots.items():
                for index, variant in enumerate(slot.variants):
                    yield (name, "variants", index), variant
            yield from _listed(
                {
                    "consequences": piece.consequences,
                    "hooks": piece.hooks,
                    "rumours": piece.rumours,
                    "wound_cards": piece.wound_cards,
                    "vignettes": piece.vignettes,
                }
            )
        case Variant():
            yield from _listed({"clues": piece.clues, "consequences": piece.consequences})
        case CrewMember():
            for index, trait in enumerate(piece.traits):
                yield ("traits", index), trait
        case WoundCard():
            yield ("scar",), piece.scar
        case RestingPlace():
            yield from _listed({"actions": piece.actions})
        case _:
            return


def _listed(
    lists: Mapping[str, Sequence[Piece]],
) -> Iterator[tuple[tuple[str | int, ...], Piece]]:
    """Each piece in the given list fields, with its path: the field name and its index."""
    for field, pieces in lists.items():
        for index, inner in enumerate(pieces):
            yield (field, index), inner


def picture_of(piece: Piece) -> Picture | None:
    """The picture a piece carries, for the kinds that carry one."""
    match piece:
        case (
            Challenge()
            | Vignette()
            | CrewMember()
            | Item()
            | Rite()
            | Custom()
            | MoodPlate()
            | RestingPlace()
        ):
            return piece.picture
        case _:
            return None


class Content:
    """One setting's content, every piece reachable by its bare id.

    `load_content` builds it only once the setting has passed its checks, so ids are unique
    across kinds and every reference lands. The lookups are read-only.
    """

    def __init__(self, entries: Iterable[Entry], content_hash: str) -> None:
        self._entries: dict[str, Entry] = {entry.piece.id: entry for entry in entries}
        self._hash = content_hash

        self.challenges = self._of(Challenge)
        self.variants = self._of(Variant)
        self.clues = self._of(Clue)
        self.hooks = self._of(Hook)
        self.rumours = self._of(Rumour)
        self.vignettes = self._of(Vignette)
        # Every wound card: the generic ones and each challenge's own two.
        self.wound_cards = self._of(WoundCard)
        self.generic_wound_cards: Mapping[str, WoundCard] = MappingProxyType(
            {
                card_id: card
                for card_id, card in self.wound_cards.items()
                if self.owner_of(card_id) is None
            }
        )
        # Crew traits and the scars on wound cards.
        self.traits = self._of(Trait)
        self.crew = self._of(CrewMember)
        self.items = self._of(Item)
        self.rites = self._of(Rite)
        self.customs = self._of(Custom)
        self.stances = self._of(Stance)
        # Every consequence entry: each challenge's core list and its variants' entries.
        self.consequences = self._of(ConsequenceEntry)
        self.conditions = self._of(Condition)
        self.moods = self._of(MoodPlate)
        self.resting_places = self._of(RestingPlace)
        # Every resting place's actions; `owner_of` gives an action's place.
        self.rest_actions = self._of(RestAction)
        self.pictures: Mapping[str, Picture] = MappingProxyType(
            {
                picture.id: picture
                for entry in self._entries.values()
                if (picture := picture_of(entry.piece)) is not None
            }
        )

    def _of[P: Piece](self, kind: type[P]) -> Mapping[str, P]:
        return MappingProxyType(
            {
                piece_id: entry.piece
                for piece_id, entry in self._entries.items()
                if isinstance(entry.piece, kind)
            }
        )

    def _entry(self, piece_id: str) -> Entry:
        try:
            return self._entries[piece_id]
        except KeyError:
            raise KeyError(f"no content has the id {piece_id!r}") from None

    def get(self, piece_id: str) -> Piece:
        """Any piece by its bare id, whatever its kind."""
        return self._entry(piece_id).piece

    def owner_of(self, piece_id: str) -> str | None:
        """The id of the piece `piece_id` sits in (a clue's variant, a variant's challenge, a
        consequence entry's challenge or variant, a trait's crew member, a scar's wound card, an
        action's resting place), or None for a top-level piece."""
        return self._entry(piece_id).owner

    def content_hash(self) -> str:
        """sha256 over the setting's files' bytes, in sorted order: which content a result used."""
        return self._hash

    def with_replaced(self, pieces: Iterable[Piece]) -> "Content":
        """A copy in which each given top-level piece, nested pieces included, stands in for the
        one with its id and kind; this content is left as it is. For eval probes that re-describe
        content: the caller keeps every id and reference as it was, so the copy needs no new
        checks, and it keeps this setting's hash, since it was not read from the files."""
        replacements = {piece.id: piece for piece in pieces}
        for piece_id, piece in replacements.items():
            entry = self._entries.get(piece_id)
            if entry is None or entry.owner is not None or type(entry.piece) is not type(piece):
                raise ValueError(f"{piece_id!r} is not a top-level {type(piece).__name__} here")
        roots = [
            replace(entry, piece=replacements.get(entry.piece.id, entry.piece))
            for entry in self._entries.values()
            if entry.owner is None
        ]
        return Content(expand(roots), self._hash)
