"""The two ways a probe twin differs from its base case: content re-described, and the loadout
reordered. Both work on copies; the shared content and the base's setup are never changed.

An override re-describes one prose field of one piece, keyed `<content id>.<field>`: never an id,
a reference to another piece or a fixed choice (a kind, a family), so a re-described setting has
exactly the base's ids and references and needs no new checks. A shuffle puts the forward members,
each one's items and the customs in a seeded order other than the base's.
"""

import random
from collections.abc import Mapping, Sequence

from pydantic import BaseModel, ValidationError

from narrative_rogue.arbiter.setup import EncounterSetup
from narrative_rogue.content.library import Content
from narrative_rogue.content.models import Piece

__all__ = ["ProbeError", "redescribe", "shuffled"]

# Seeded shuffles tried for an order other than the base's. With anything to reorder, a try keeps
# the base's order at most half the time, so running out means there is nothing to reorder.
_SHUFFLE_TRIES = 64


class ProbeError(ValueError):
    """A probe that cannot be applied, with every problem found."""

    def __init__(self, problems: Sequence[str]) -> None:
        self.problems = tuple(problems)
        listed = "\n".join(f"  {problem}" for problem in self.problems)
        super().__init__(f"{len(self.problems)} problem(s) in the probe:\n{listed}")


# --- re-described content -------------------------------------------------------------------------


def redescribe(content: Content, overrides: Mapping[str, str]) -> Content:
    """A copy of `content` with each override's text in its field, or `ProbeError` listing every
    override that names no piece, no prose field of it, or text the field does not take."""
    if not overrides:
        return content
    problems: list[str] = []
    texts: dict[str, dict[str, str]] = {}
    for key, text in overrides.items():
        piece_id, dot, field = key.partition(".")
        problem = (
            "an override is keyed <content id>.<field>"
            if not dot or "." in field
            else _field_problem(content, piece_id, field)
        )
        if problem is None:
            texts.setdefault(piece_id, {})[field] = text
        else:
            problems.append(f"{key!r}: {problem}")

    changed: dict[str, Piece] = {}
    for piece_id, fields in texts.items():
        piece = content.get(piece_id)
        try:
            changed[piece_id] = type(piece).model_validate({**piece.model_dump(), **fields})
        except ValidationError as error:
            problems += [
                f"'{piece_id}.{'.'.join(str(part) for part in detail['loc'])}': {detail['msg']}"
                for detail in error.errors()
            ]
    if problems:
        raise ProbeError(problems)

    roots = dict.fromkeys(_root_of(content, piece_id) for piece_id in changed)
    return content.with_replaced(_rebuilt_piece(content.get(root), changed) for root in roots)


def _field_problem(content: Content, piece_id: str, field: str) -> str | None:
    """Why `field` of the piece cannot be re-described, or None when it can."""
    if not _is_content_id(content, piece_id):
        return f"no content has the id {piece_id!r}"
    piece = content.get(piece_id)
    kind = type(piece).__name__
    info = type(piece).model_fields.get(field)
    if info is None:
        return f"a {kind} has no field {field!r}"
    # Prose fields are plain strings; ids and references are strings holding a content id, and
    # fixed choices are Literals.
    value = getattr(piece, field)
    if field == "id" or info.annotation is not str or _is_content_id(content, value):
        return (
            f"{field!r} of a {kind} is not prose; an override re-describes, it never changes an "
            f"id, a reference or a fixed choice"
        )
    return None


def _is_content_id(content: Content, value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        content.get(value)
    except KeyError:
        return False
    return True


def _root_of(content: Content, piece_id: str) -> str:
    """The top-level piece that `piece_id` sits in, or `piece_id` itself."""
    while (owner := content.owner_of(piece_id)) is not None:
        piece_id = owner
    return piece_id


def _rebuilt_piece(piece: Piece, changed: Mapping[str, Piece]) -> Piece:
    rebuilt = _rebuilt(piece, changed)
    assert isinstance(rebuilt, Piece)
    return rebuilt


def _rebuilt(value: object, changed: Mapping[str, Piece]) -> object:
    """`value` with every piece inside it (itself included) whose id is in `changed` replaced by
    its changed copy; frozen models along the way are copied, untouched parts are kept as is."""
    if isinstance(value, tuple):
        items = tuple(_rebuilt(item, changed) for item in value)
        unchanged = all(new is old for new, old in zip(items, value, strict=True))
        return value if unchanged else items
    if not isinstance(value, BaseModel):
        return value
    if isinstance(value, Piece) and value.id in changed:
        value = changed[value.id]
    updates = {
        name: new
        for name in type(value).model_fields
        if (new := _rebuilt(old := getattr(value, name), changed)) is not old
    }
    return value.model_copy(update=updates) if updates else value


# --- a reordered loadout --------------------------------------------------------------------------


def shuffled(setup: EncounterSetup, seed: int) -> EncounterSetup:
    """The setup with its forward members, each one's items and its customs in a seeded order
    other than their own; `ProbeError` when there is nothing to reorder."""
    rng = random.Random(seed)
    loadout = setup.loadout
    for _ in range(_SHUFFLE_TRIES):
        forward = [
            pick.model_copy(update={"items": _shuffled(pick.items, rng)})
            for pick in loadout.forward
        ]
        rng.shuffle(forward)
        reordered = loadout.model_copy(
            update={"forward": tuple(forward), "customs": _shuffled(loadout.customs, rng)}
        )
        if reordered != loadout:
            return setup.model_copy(update={"loadout": reordered})
    raise ProbeError(
        [
            "a shuffle needs something to reorder: two or more forward members, a member "
            "carrying two items, or two or more customs"
        ]
    )


def _shuffled(ids: tuple[str, ...], rng: random.Random) -> tuple[str, ...]:
    reordered = list(ids)
    rng.shuffle(reordered)
    return tuple(reordered)
