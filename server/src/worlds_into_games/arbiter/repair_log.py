"""The shared terms of a repair: its log, its limits and its rejection.

`arbiter.enforce` (the judgement, and the whole episode) and `arbiter.enforce_story` (the told
story) both write to one `RepairLog` per episode and use these helpers on its lists, so neither
imports the other's internals.
"""

from collections.abc import Callable, Sequence

from worlds_into_games.arbiter.corrections import Correction, CorrectionKind
from worlds_into_games.arbiter.dropped_effect import PutBack
from worlds_into_games.arbiter.encounter import ALL_TURNS
from worlds_into_games.arbiter.piece_credit import Credit

__all__ = [
    "MAX_BEATS_PER_TURN",
    "MAX_PICTURES_PER_BEAT",
    "TURNS",
    "EpisodeRejected",
    "Indexed",
    "RepairLog",
    "first_of_each",
    "indexed",
    "kept",
    "values",
    "within",
]

TURNS = len(ALL_TURNS)
MAX_BEATS_PER_TURN = 5
MAX_PICTURES_PER_BEAT = 2


class EpisodeRejected(Exception):
    """An episode no repair can make legal, so none of it can be shown."""


class RepairLog:
    """The corrections in the order made, and, for each detail dropped that the outcome reads,
    what puts it back (by the correction's position), so its effect can be judged."""

    def __init__(self) -> None:
        self.corrections: list[Correction] = []
        self.put_backs: dict[int, PutBack] = {}

    def add(
        self, kind: CorrectionKind, where: str, detail: str, put_back: PutBack | None = None
    ) -> None:
        if put_back is not None:
            self.put_backs[len(self.corrections)] = put_back
        self.corrections.append(Correction(kind, where, detail))

    def credited(self, credits: Sequence[Credit]) -> list[str | None]:
        """Each entry's piece as credited (None: dropped), recording every change made to get
        there."""
        self.corrections.extend(c.correction for c in credits if c.correction is not None)
        return [credit.piece for credit in credits]


# Lists are repaired as (position in the episode as sent, entry) pairs, so every path names the
# entry the model wrote, whatever was dropped before it.
type Indexed[T] = list[tuple[int, T]]


def indexed[T](entries: Sequence[T]) -> Indexed[T]:
    return list(enumerate(entries))


def values[T](entries: Indexed[T]) -> tuple[T, ...]:
    return tuple(entry for _, entry in entries)


def kept[T](
    entries: Indexed[T],
    path: str,
    kind: CorrectionKind | Callable[[T], CorrectionKind],
    problem: Callable[[T], str | None],
    log: RepairLog,
    put_back: Callable[[T], PutBack] | None = None,
) -> Indexed[T]:
    """The entries `problem` finds nothing wrong with; each other one is dropped and recorded as
    `kind` (or the kind it gives that entry), with what puts it back when the outcome reads it
    (`put_back`)."""
    survivors: Indexed[T] = []
    for position, entry in entries:
        reason = problem(entry)
        if reason is None:
            survivors.append((position, entry))
        else:
            restore = put_back(entry) if put_back is not None else None
            dropped_as = kind(entry) if callable(kind) else kind
            log.add(dropped_as, f"{path}[{position}]", f"dropped: {reason}", restore)
    return survivors


def within[T](
    entries: Indexed[T], limit: int, path: str, what: str, log: RepairLog
) -> Indexed[T]:
    """The first `limit` entries (shape); each one beyond is trimmed and recorded."""
    for position, _ in entries[limit:]:
        log.add("shape", f"{path}[{position}]", f"trimmed: at most {limit} {what}")
    return entries[:limit]


def first_of_each[T](
    entries: Indexed[T], key: Callable[[T], str], path: str, again: str, log: RepairLog
) -> Indexed[T]:
    """Each key's first entry (shape); a later one is trimmed and recorded as `again`."""
    seen: set[str] = set()
    first: Indexed[T] = []
    for position, entry in entries:
        named = key(entry)
        if named in seen:
            log.add("shape", f"{path}[{position}]", f"trimmed: {named!r} {again}")
            continue
        seen.add(named)
        first.append((position, entry))
    return first
