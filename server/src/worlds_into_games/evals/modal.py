"""Each (arm, case)'s modal kinds: a run's calls grouped by arm and case, the kind a group's ok
calls end each turn with most often, the kinds its ok calls end the encounter with most often in
any order, and the one ok call per case the grader and the blind export read.

`Modal` counts any keys and lists the most frequent in a tie order of its own; a tie is reported
as one and leaves no modal value. Per turn, the keys are the kinds of the ok calls' picks
(`evals.picks`), worst first in a tie (`KIND_ORDER`). Over the encounter, the keys are each ok
call's kind multiset: its three turns' kinds with the turns forgotten, written worst first, since
the player sees what the crew gained and lost, not which page it fell on (the owner's "Steady
enough", concept/decisions.md). A case's modal multiset is undefined in a tie or without an ok
call.

Scoring judges accuracy's anchor check and grandiosity by the modal multisets, reports the
per-turn modals and steadiness by kinds alone beside them, and judges consistency and rewording
by the case's modal outcome under the owner's one-gain slack (`evals.outcomes`). The grader (and
the blind export) look only at a modal episode, an ok call that ends with the case's modal outcome
and one of its typical good counts, so each sees what an arm typically does on a case. Which
matching episode is taken is chosen by a seed, so a run's choice can be made again.
"""

import random
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from worlds_into_games.arbiter.encounter import ALL_TURNS
from worlds_into_games.evals.arms import ArmRole, in_registry_order
from worlds_into_games.evals.cases import EvalCase
from worlds_into_games.evals.outcomes import outcome_modal
from worlds_into_games.evals.picks import KIND_ORDER, PickKind
from worlds_into_games.evals.records import CallRecord

__all__ = [
    "CallGroups",
    "KindMultiset",
    "KindVector",
    "Modal",
    "ModalEpisode",
    "ModalEpisodes",
    "Unchosen",
    "UnchosenReason",
    "group_calls",
    "kind_multiset",
    "modal_episodes",
    "multiset_modal",
    "turn_modals",
]

# arm -> case id -> the calls on that case, in record order.
CallGroups = dict[str, dict[str, list[CallRecord]]]

# One kind per turn, in turn order: a call's own.
KindVector = tuple[PickKind, ...]

# A call's kinds over the encounter, the turns forgotten: worst first.
KindMultiset = tuple[PickKind, ...]


def group_calls(records: Iterable[CallRecord]) -> CallGroups:
    """A run's calls by arm and then by case, each group in record order. Arms come in the order
    the registry lists them; an arm it no longer has comes after, in the order first met."""
    groups: CallGroups = {}
    for record in records:
        groups.setdefault(record.arm, {}).setdefault(record.case, []).append(record)
    return {arm: groups[arm] for arm in in_registry_order(groups)}


@dataclass(frozen=True)
class Modal[K]:
    """How often each key was given, and the order to list keys in a tie; `order` lists every key
    `counts` may hold."""

    counts: Mapping[K, int]
    order: Sequence[K]

    @property
    def count(self) -> int:
        """How often the most frequent key was given; 0 when none was."""
        return max(self.counts.values(), default=0)

    @property
    def top(self) -> tuple[K, ...]:
        """The keys given most often, in `order`: one, several in a tie, none when none was
        given."""
        most = self.count
        return tuple(key for key in self.order if most and self.counts.get(key, 0) == most)

    @property
    def tie(self) -> bool:
        return len(self.top) > 1

    @property
    def value(self) -> K | None:
        """The modal key, or None for a tie or when none was given."""
        top = self.top
        return top[0] if len(top) == 1 else None


def _judged(records: Iterable[CallRecord]) -> list[KindVector]:
    """The kinds of each ok call, in record order; a failed call gives none."""
    return [
        kinds for record in records if record.status == "ok" and (kinds := record.kinds) is not None
    ]


def turn_modals(records: Iterable[CallRecord]) -> tuple[Modal[PickKind], ...]:
    """One modal per turn, in turn order, over the kinds `records`' ok calls ended it with."""
    judged = _judged(records)
    return tuple(
        Modal(Counter(kinds[turn - 1] for kinds in judged), order=KIND_ORDER) for turn in ALL_TURNS
    )


def kind_multiset(kinds: Iterable[PickKind]) -> KindMultiset:
    """A call's kinds with the turns forgotten, worst first."""
    return tuple(sorted(kinds, key=lambda kind: kind.rank))


def multiset_modal(records: Iterable[CallRecord]) -> Modal[KindMultiset]:
    """The modal over the kind multisets `records`' ok calls ended the encounter with; in a tie
    the multisets are listed worst first, kind by kind."""
    counts = Counter(kind_multiset(kinds) for kinds in _judged(records))
    order = sorted(counts, key=lambda multiset: [kind.rank for kind in multiset])
    return Modal(counts, order=order)


# --- one modal episode per arm and case -----------------------------------------------------------

UnchosenReason = Literal["tie", "no ok episode"]


@dataclass(frozen=True)
class ModalEpisode:
    """One ok call of `arm` on `case` that ends as the case typically does: with its modal
    outcome's losses and one of its typical good counts."""

    arm: str
    role: ArmRole
    case: EvalCase
    record: CallRecord

    @property
    def kinds(self) -> KindVector:
        """The call's own kinds, turn by turn."""
        assert self.record.kinds is not None
        return self.record.kinds


@dataclass(frozen=True)
class Unchosen:
    """An (arm, case) with no modal episode to take, and why: its outcomes tied, or no call was
    ok. A defined modal outcome's typical goods are always some ok call's own, so one always
    matches."""

    arm: str
    case: str
    reason: UnchosenReason


@dataclass(frozen=True)
class ModalEpisodes:
    episodes: tuple[ModalEpisode, ...]
    unchosen: tuple[Unchosen, ...]


def modal_episodes(
    records: Sequence[CallRecord], cases: Sequence[EvalCase], *, seed: int | str
) -> ModalEpisodes:
    """For every arm in `records` and every scored case the run called, one ok call that ends with
    the case's modal outcome and one of its typical good counts, chosen by `seed`, arm by arm in
    case order. A case whose modal outcome is undefined is left unchosen with its reason."""
    called = {record.case for record in records}
    scored = [case for case in cases if case.scored and case.id in called]
    episodes: list[ModalEpisode] = []
    unchosen: list[Unchosen] = []
    for arm, by_case in group_calls(records).items():
        role = next(iter(by_case.values()))[0].role
        for case in scored:
            calls = by_case.get(case.id, [])
            modal = outcome_modal(_judged(calls))
            matching = sorted(
                (
                    r
                    for r in calls
                    if r.status == "ok" and r.kinds is not None and modal.typical_of(r.kinds)
                ),
                key=lambda r: r.repeat,
            )
            if not matching:
                reason: UnchosenReason = "tie" if modal.tie else "no ok episode"
                unchosen.append(Unchosen(arm=arm, case=case.id, reason=reason))
                continue
            chosen = random.Random(f"{seed}/{arm}/{case.id}").choice(matching)
            episodes.append(ModalEpisode(arm=arm, role=role, case=case, record=chosen))
    return ModalEpisodes(episodes=tuple(episodes), unchosen=tuple(unchosen))
