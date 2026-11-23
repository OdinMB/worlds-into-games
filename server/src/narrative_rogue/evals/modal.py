"""Each (arm, case)'s modal grade: a run's calls grouped by arm and case, the grade a group's ok
calls give most often, and the ok calls that carry it.

A tie is reported as one: several grades given equally often leave the group without a modal
grade. Scoring judges accuracy and consistency by the modal grade; the grader (and the blind
export) look only at episodes whose grade is their group's modal grade, so each sees what an arm
typically does on a case. Which of those episodes is taken is chosen by a seed, so a run's picks
can be made again.
"""

import random
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from narrative_rogue.arbiter.episode import Grade
from narrative_rogue.evals.arms import ArmRole, in_registry_order
from narrative_rogue.evals.cases import EvalCase
from narrative_rogue.evals.records import CallRecord

__all__ = [
    "CallGroups",
    "Modal",
    "ModalPick",
    "ModalPicks",
    "Unpicked",
    "UnpickedReason",
    "group_calls",
    "modal_of",
    "pick_modal_calls",
]

# arm -> case id -> the calls on that case, in record order.
CallGroups = dict[str, dict[str, list[CallRecord]]]


def group_calls(records: Iterable[CallRecord]) -> CallGroups:
    """A run's calls by arm and then by case, each group in record order. Arms come in the order
    the registry lists them; an arm it no longer has comes after, in the order first met."""
    groups: CallGroups = {}
    for record in records:
        groups.setdefault(record.arm, {}).setdefault(record.case, []).append(record)
    return {arm: groups[arm] for arm in in_registry_order(groups)}


@dataclass(frozen=True)
class Modal:
    """The grades a group's ok calls gave, each with how often."""

    counts: Mapping[Grade, int]

    @property
    def count(self) -> int:
        """How often the most frequent grade was given; 0 without an ok call."""
        return max(self.counts.values(), default=0)

    @property
    def top(self) -> tuple[Grade, ...]:
        """The grades given most often, worst first: one, several in a tie, none without an ok
        call."""
        most = self.count
        return tuple(grade for grade in Grade if most and self.counts.get(grade, 0) == most)

    @property
    def tie(self) -> bool:
        return len(self.top) > 1

    @property
    def grade(self) -> Grade | None:
        """The modal grade, or None for a tie or a group without an ok call."""
        top = self.top
        return top[0] if len(top) == 1 else None


def modal_of(records: Iterable[CallRecord]) -> Modal:
    """The grades of `records`' ok calls, counted; a failed call gives none."""
    return Modal(
        Counter(
            record.grade
            for record in records
            if record.status == "ok" and record.grade is not None
        )
    )


# --- one modal episode per arm and case -----------------------------------------------------------

UnpickedReason = Literal["tie", "no ok episode"]


@dataclass(frozen=True)
class ModalPick:
    """One ok call of `arm` on `case` whose grade is their modal grade."""

    arm: str
    role: ArmRole
    case: EvalCase
    record: CallRecord

    @property
    def grade(self) -> Grade:
        assert self.record.grade is not None
        return self.record.grade


@dataclass(frozen=True)
class Unpicked:
    """An (arm, case) with no modal episode to take, and why."""

    arm: str
    case: str
    reason: UnpickedReason


@dataclass(frozen=True)
class ModalPicks:
    picks: tuple[ModalPick, ...]
    unpicked: tuple[Unpicked, ...]


def pick_modal_calls(
    records: Sequence[CallRecord], cases: Sequence[EvalCase], *, seed: int | str
) -> ModalPicks:
    """For every arm in `records` and every scored case the run called, one ok call whose grade
    is the modal grade, chosen by `seed`, arm by arm in case order. A case where the arm's grades
    tie, or where it has no ok call, is left unpicked with its reason."""
    called = {record.case for record in records}
    scored = [case for case in cases if case.scored and case.id in called]
    picks: list[ModalPick] = []
    unpicked: list[Unpicked] = []
    for arm, by_case in group_calls(records).items():
        role = next(iter(by_case.values()))[0].role
        for case in scored:
            calls = by_case.get(case.id, [])
            modal = modal_of(calls)
            if modal.grade is None:
                reason: UnpickedReason = "tie" if modal.tie else "no ok episode"
                unpicked.append(Unpicked(arm=arm, case=case.id, reason=reason))
                continue
            carrying = sorted(
                (r for r in calls if r.status == "ok" and r.grade == modal.grade),
                key=lambda r: r.repeat,
            )
            chosen = random.Random(f"{seed}/{arm}/{case.id}").choice(carrying)
            picks.append(ModalPick(arm=arm, role=role, case=case, record=chosen))
    return ModalPicks(picks=tuple(picks), unpicked=tuple(unpicked))
