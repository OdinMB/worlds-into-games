"""A turn's consequence as the bake-off sees it: its kind, what a case accepts on a turn, the kind
order and the wide-swing rule.

Each of an episode's three turns ends with one entry from the encounter's consequence list, or with
none (ADR-0005). A `TurnPick` is that end as the server kept it: the entry's id and its kind, which
is the entry's severity (good, bad or grave), or `none` for a turn that kept no pick. "Pick"
always means this; the episode the grader and the blind export take is a modal episode
(`evals.modal`).

A case expects each turn to end in one of a few ways, written as tokens: a kind word (`good`,
`bad`, `grave`, `none`) or the id of an entry on its encounter's list. A `TurnExpectation` accepts
a pick whose entry it names or whose kind it names; an id names only itself, so naming one gift
accepts no other good entry. Its `kinds` are the kinds it names plus each named id's severity, for
the checks made on kinds alone (an anchor far from its expectation, the grader's verdict).

The kinds run worst first, grave < bad < none < good (`KIND_ORDER`); a kind's rank is its place
there. Grave against good is the one wide swing: an anchor's modal kind that far from every kind
its case expects on a turn is not a near miss (gate 1).
"""

from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, model_validator

from worlds_into_games.content.models import ConsequenceEntry, Severity

__all__ = [
    "KIND_ORDER",
    "PickKind",
    "TurnExpectation",
    "TurnPick",
    "UnknownTokens",
    "is_wide",
]


class PickKind(StrEnum):
    """How a turn ended, worst first. good, bad and grave share their values with
    `content.models.Severity`, so an entry's kind is `PickKind(entry.severity)`."""

    grave = "grave"
    bad = "bad"
    none = "none"
    good = "good"

    @property
    def rank(self) -> int:
        """The kind's place in `KIND_ORDER`, 0 for grave."""
        return KIND_ORDER.index(self)


# The kinds from worst to best; a kind's rank is its index.
KIND_ORDER: tuple[PickKind, ...] = tuple(PickKind)


def is_wide(a: PickKind, b: PickKind) -> bool:
    """Whether two kinds are a wide swing apart: grave against good, either way round."""
    return {a, b} == {PickKind.grave, PickKind.good}


class _Frozen(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class TurnPick(_Frozen):
    """How one turn ended: the kept entry's id and its kind, or no entry and `none`."""

    entry: str | None
    kind: PickKind

    @model_validator(mode="after")
    def _none_exactly_without_an_entry(self) -> Self:
        if (self.entry is None) != (self.kind is PickKind.none):
            raise ValueError(
                f"a pick is of kind none exactly when it names no entry, not {self.kind} with "
                f"entry {self.entry!r}"
            )
        return self

    @classmethod
    def of(cls, entry: ConsequenceEntry | None) -> Self:
        """The pick a turn that kept `entry` ended with; `none` for a turn that kept none."""
        if entry is None:
            return cls(entry=None, kind=PickKind.none)
        return cls(entry=entry.id, kind=PickKind(entry.severity))


class UnknownTokens(ValueError):
    """Tokens of an expectation that are neither a kind nor an entry on the encounter's list."""

    def __init__(self, tokens: Sequence[str]) -> None:
        self.tokens = tuple(tokens)
        super().__init__(
            f"{', '.join(map(repr, self.tokens))}: neither a kind "
            f"({', '.join(KIND_ORDER)}) nor an entry on the encounter's consequence list"
        )


class TurnExpectation(_Frozen):
    """The ways a case accepts one turn ending: `tokens` as the case wrote them, the entry `ids`
    and the `named_kinds` among them, and `kinds`, the named kinds with each named id's
    severity."""

    tokens: tuple[str, ...]
    ids: frozenset[str]
    named_kinds: frozenset[PickKind]
    kinds: frozenset[PickKind]

    @classmethod
    def of(cls, tokens: Sequence[str], severities: Mapping[str, Severity]) -> Self:
        """The expectation `tokens` write, read against an encounter's list, given as each entry
        id's severity. `UnknownTokens` naming every token that is neither."""
        named = frozenset(PickKind(token) for token in tokens if token in KIND_ORDER)
        ids = frozenset(token for token in tokens if token not in KIND_ORDER)
        unknown = [token for token in dict.fromkeys(tokens) if token in ids - severities.keys()]
        if unknown:
            raise UnknownTokens(unknown)
        return cls(
            tokens=tuple(tokens),
            ids=ids,
            named_kinds=named,
            kinds=named | {PickKind(severities[entry]) for entry in ids},
        )

    def accepts(self, pick: TurnPick) -> bool:
        """Whether the turn ending with `pick` is one this expectation allows: its entry is named,
        or its kind is (a named id accepts only itself)."""
        return pick.entry in self.ids or pick.kind in self.named_kinds
