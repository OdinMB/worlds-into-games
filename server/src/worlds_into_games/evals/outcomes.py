"""How a case's calls end the encounter under the owner's one-gain slack, which gates 2 and 3
judge by (ADR-0009).

The owner's "Steady enough" (concept/decisions.md, 2026-11-24): repeats count as steady when they
end with the same kinds of consequence in any order, and repeats whose losses and grave harms
match still count as steady when their gains differ by at most one. So two calls end the same way
when their losses, the bad and grave picks over the encounter, match as kinds, and their good
counts differ by at most one.

That relation is not transitive (no good, one good and two goods), so a case's calls are grouped:
an `Outcome` is one loss multiset with a span of one in goods, and holds every call with those
losses and a good count in the span. It is written with the good counts its calls actually give,
so a span its calls fill on one side only is that one count.

A case's modal outcome is the outcome holding the most of its calls. Where several hold as many:
if they share calls (the same losses and a good count in common), the case is not split, and the
one with fewer goods is taken, worst first as in every tie here; if any two share none, there is
no modal outcome, as in a tie of kind multisets. Its typical goods are the good count, or the two
counts in a tie, that its calls give most often: the outcome without the stray call its span may
have taken in on one side.

A set of cases agrees (gate 3) when every case has a modal outcome, all with the same losses, and
their typical goods lie within one of each other.
"""

from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict

from worlds_into_games.evals.picks import KIND_ORDER, PickKind

__all__ = ["Outcome", "OutcomeModal", "outcome_modal", "outcomes_agree"]

_LOSSES = (PickKind.grave, PickKind.bad)


def _losses_in(kinds: Iterable[PickKind]) -> tuple[PickKind, ...]:
    """A call's grave and bad kinds, worst first."""
    return tuple(sorted((kind for kind in kinds if kind in _LOSSES), key=lambda k: k.rank))


def _goods_in(kinds: Iterable[PickKind]) -> int:
    return sum(kind is PickKind.good for kind in kinds)


class Outcome(BaseModel):
    """One way a case's calls end the encounter: its `losses`, the grave and bad kinds worst
    first, and the good counts its calls give, one count or two adjacent ones, ascending."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    losses: tuple[PickKind, ...]
    goods: tuple[int, ...]

    def holds(self, kinds: Sequence[PickKind]) -> bool:
        """Whether a call ending with `kinds`, in any order, ends this way."""
        return _losses_in(kinds) == self.losses and _goods_in(kinds) in self.goods

    @property
    def label(self) -> str:
        """The outcome as a report reads it: its losses, then its goods."""
        losses = " + ".join(self.losses) or "no loss"
        if self.goods == (0,):
            goods = "no good"
        else:
            goods = "-".join(str(count) for count in self.goods) + " good"
        return f"{losses}, {goods}"


def _worst_first(outcome: Outcome) -> tuple[list[int], tuple[int, ...]]:
    """The order outcomes are listed in: graves first, then more bad, then fewer goods."""
    return [*(kind.rank for kind in outcome.losses), len(KIND_ORDER)], outcome.goods


@dataclass(frozen=True)
class OutcomeModal:
    """A case's outcomes and how many calls each holds (`counts`; a call can sit in two), the
    outcomes holding the most, worst first (`top`), the modal one (`value`, None in a tie or
    without a call) and its `typical` goods, ascending (empty without a modal outcome)."""

    counts: Mapping[Outcome, int]
    top: tuple[Outcome, ...]
    value: Outcome | None
    typical: tuple[int, ...]

    @property
    def count(self) -> int:
        """How many calls the outcomes holding the most hold; 0 without a call."""
        return max(self.counts.values(), default=0)

    @property
    def tie(self) -> bool:
        """Whether outcomes sharing no call hold the most calls."""
        return bool(self.top) and self.value is None

    def typical_of(self, kinds: Sequence[PickKind]) -> bool:
        """Whether a call ending with `kinds`, in any order, ends with the modal outcome's losses
        and one of its typical goods: as the case typically ends. Never without a modal one."""
        return (
            self.value is not None
            and _losses_in(kinds) == self.value.losses
            and _goods_in(kinds) in self.typical
        )


def outcome_modal(calls: Iterable[Sequence[PickKind]]) -> OutcomeModal:
    """The outcomes the calls, each given as its kinds, end the encounter with, and the modal
    one."""
    tallies = Counter((_losses_in(kinds), _goods_in(kinds)) for kinds in calls)
    counts: dict[Outcome, int] = {}
    for losses, goods in tallies:
        for low in (goods - 1, goods):
            held = {
                given: n
                for (lost, given), n in tallies.items()
                if lost == losses and low <= given <= low + 1
            }
            counts[Outcome(losses=losses, goods=tuple(sorted(held)))] = sum(held.values())
    most = max(counts.values(), default=0)
    top = tuple(sorted((o for o, n in counts.items() if n == most), key=_worst_first))
    value = top[0] if top and _share_calls(top) else None
    return OutcomeModal(counts=counts, top=top, value=value, typical=_typical(value, tallies))


def _share_calls(outcomes: Sequence[Outcome]) -> bool:
    """Whether every outcome holds some call all the others hold too: the same losses and a good
    count in common."""
    first = outcomes[0]
    common = set(first.goods).intersection(*(o.goods for o in outcomes[1:]))
    return all(o.losses == first.losses for o in outcomes) and bool(common)


def _typical(
    outcome: Outcome | None, tallies: Mapping[tuple[tuple[PickKind, ...], int], int]
) -> tuple[int, ...]:
    """The good counts the outcome's calls give most often, ascending; none without one."""
    if outcome is None:
        return ()
    given = {g: tallies[(outcome.losses, g)] for g in outcome.goods}
    most = max(given.values())
    return tuple(g for g in outcome.goods if given[g] == most)


def outcomes_agree(cases: Collection[tuple[Outcome, tuple[int, ...]] | None]) -> bool:
    """Whether cases, each given as its modal outcome and typical goods (None without one), end
    the same way: every one has a modal outcome, all with the same losses, and their typical goods
    lie within one."""
    if not cases or any(case is None for case in cases):
        return False
    defined = [case for case in cases if case is not None]
    typical = [g for _, goods in defined for g in goods]
    return len({outcome.losses for outcome, _ in defined}) == 1 and (
        max(typical) - min(typical) <= 1
    )
