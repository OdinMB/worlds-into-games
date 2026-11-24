"""Each (arm, case)'s modal kinds: a run's calls grouped by arm and case, the kind a group's ok
calls end each turn with most often, and the ok calls that end every turn that way.

`Modal` counts any keys and lists the most frequent in a tie order of its own; a tie is reported
as one and leaves no modal value. Per turn, the keys are the kinds of the ok calls' picks
(`evals.picks`), worst first in a tie (`KIND_ORDER`). A case's kind vector is its three turns'
modal kinds, undefined when any turn ties or no call was ok. Scoring judges consistency, rewording
and grandiosity by these; the grader (and the blind export) look only at a modal episode, an ok
call whose own kinds are the case's kind vector, so each sees what an arm typically does on a
case. Which matching episode is taken is chosen by a seed, so a run's choice can be made again.
"""

import random
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from narrative_rogue.arbiter.encounter import ALL_TURNS
from narrative_rogue.evals.arms import ArmRole, in_registry_order
from narrative_rogue.evals.cases import EvalCase
from narrative_rogue.evals.picks import KIND_ORDER, PickKind
from narrative_rogue.evals.records import CallRecord

__all__ = [
    "CallGroups",
    "KindVector",
    "Modal",
    "ModalEpisode",
    "ModalEpisodes",
    "Unchosen",
    "UnchosenReason",
    "group_calls",
    "kind_vector",
    "modal_episodes",
    "turn_modals",
]

# arm -> case id -> the calls on that case, in record order.
CallGroups = dict[str, dict[str, list[CallRecord]]]

# One kind per turn, in turn order: a call's own, or a case's modal ones.
KindVector = tuple[PickKind, ...]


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


def turn_modals(records: Iterable[CallRecord]) -> tuple[Modal[PickKind], ...]:
    """One modal per turn, in turn order, over the kinds `records`' ok calls ended it with; a
    failed call gives none."""
    judged = [
        kinds for record in records if record.status == "ok" and (kinds := record.kinds) is not None
    ]
    return tuple(
        Modal(Counter(kinds[turn - 1] for kinds in judged), order=KIND_ORDER) for turn in ALL_TURNS
    )


def kind_vector(modals: Sequence[Modal[PickKind]]) -> KindVector | None:
    """Each turn's modal kind, in turn order; None when any turn ties or has no ok call."""
    vector: list[PickKind] = []
    for modal in modals:
        if modal.value is None:
            return None
        vector.append(modal.value)
    return tuple(vector)


# --- one modal episode per arm and case -----------------------------------------------------------

UnchosenReason = Literal["tie", "no ok episode", "no match"]


@dataclass(frozen=True)
class ModalEpisode:
    """One ok call of `arm` on `case` whose own kinds are the case's kind vector."""

    arm: str
    role: ArmRole
    case: EvalCase
    record: CallRecord

    @property
    def kinds(self) -> KindVector:
        assert self.record.kinds is not None
        return self.record.kinds


@dataclass(frozen=True)
class Unchosen:
    """An (arm, case) with no modal episode to take, and why: a turn tied, no call was ok, or no
    ok call ends every turn with its modal kind."""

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
    """For every arm in `records` and every scored case the run called, one ok call whose own
    kinds are the case's kind vector, chosen by `seed`, arm by arm in case order. A case whose
    kind vector is undefined, or which no ok call matches, is left unchosen with its reason."""
    called = {record.case for record in records}
    scored = [case for case in cases if case.scored and case.id in called]
    episodes: list[ModalEpisode] = []
    unchosen: list[Unchosen] = []
    for arm, by_case in group_calls(records).items():
        role = next(iter(by_case.values()))[0].role
        for case in scored:
            calls = by_case.get(case.id, [])
            modals = turn_modals(calls)
            vector = kind_vector(modals)
            matching = sorted(
                (r for r in calls if r.status == "ok" and r.kinds == vector),
                key=lambda r: r.repeat,
            )
            if not matching:
                reason = _why_unchosen(modals, vector)
                unchosen.append(Unchosen(arm=arm, case=case.id, reason=reason))
                continue
            chosen = random.Random(f"{seed}/{arm}/{case.id}").choice(matching)
            episodes.append(ModalEpisode(arm=arm, role=role, case=case, record=chosen))
    return ModalEpisodes(episodes=tuple(episodes), unchosen=tuple(unchosen))


def _why_unchosen(modals: Sequence[Modal[PickKind]], vector: KindVector | None) -> UnchosenReason:
    """Why no ok call matched: a vector none matched, a turn that tied, or no ok call at all."""
    if vector is not None:
        return "no match"
    return "tie" if any(modal.tie for modal in modals) else "no ok episode"
