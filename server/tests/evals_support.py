"""Shared builders for the bake-off's scoring and grading tests: eval cases and call records made
by hand, never by the runner, so a test states exactly the calls it scores; `has_line`, which
reads figures off a printed report without depending on its wording; and `WatchedGuard`, the real
spend guard noting the most it ever held.

The cases carry a valid setup on the fixture content, but nothing here assembles it: their
expectations name kinds only, read against no encounter's list. Only the case's id, category,
expectation, twin and probe role matter to scoring and grading. An ok call is written as its three
turns' kinds; each picks an entry named after its kind (`none` picks none).
"""

import math
import re
from collections.abc import Sequence
from typing import Any

from narrative_rogue.arbiter.setup import EncounterSetup
from narrative_rogue.evals.arms import ArmRole
from narrative_rogue.evals.cases import Category, EvalCase, Expectation, ProbeRole
from narrative_rogue.evals.cost import Reservation, SpendGuard
from narrative_rogue.evals.measured import TokenCounts
from narrative_rogue.evals.picks import PickKind, TurnExpectation, TurnPick
from narrative_rogue.evals.records import CallRecord, CallStatus, CorrectionRecord, Latency
from tests.arbiter_support import broker_setup

SETUP = EncounterSetup.model_validate(broker_setup())
GOOD, BAD, GRAVE, NONE = PickKind.good, PickKind.bad, PickKind.grave, PickKind.none

# An ok call's kinds, one per turn.
Kinds = tuple[PickKind, PickKind, PickKind]
# One call's outcome: an ok call's kinds, or how a call failed.
Outcome = Kinds | CallStatus


def every(kind: PickKind) -> Kinds:
    """An ok call ending each of its three turns with `kind`."""
    return kind, kind, kind


def expecting(*turns: Sequence[str]) -> Expectation:
    """The expectation the three turns' tokens write; kinds only, as no encounter is read."""
    first, second, third = (TurnExpectation.of(tokens, {}) for tokens in turns)
    return first, second, third


EVERY_GOOD = expecting(["good"], ["good"], ["good"])


def case(
    case_id: str,
    category: Category = "anchor",
    expect: Expectation = EVERY_GOOD,
    *,
    twin_of: str | None = None,
    probe_role: ProbeRole | None = None,
) -> EvalCase:
    return EvalCase(
        id=case_id, category=category, setup=SETUP, expect=expect, why="A test expectation.",
        twin_of=twin_of, probe_role=probe_role,
    )


def pick(kind: PickKind) -> TurnPick:
    """A turn ending with an entry named after `kind`, or with none."""
    return TurnPick(entry=None if kind is NONE else f"a-{kind}-entry", kind=kind)


def picks(kinds: Kinds) -> tuple[TurnPick, TurnPick, TurnPick]:
    first, second, third = kinds
    return pick(first), pick(second), pick(third)


def call(
    of: EvalCase,
    outcome: Outcome,
    *,
    arm: str = "luna-low",
    role: ArmRole = "candidate",
    repeat: int = 1,
    corrections: Sequence[str] = (),
    tokens: TokenCounts | None = None,
    cost_usd: float | None = None,
    latency: Latency | None = None,
    episode: dict[str, Any] | None = None,
) -> CallRecord:
    judged = isinstance(outcome, tuple)
    return CallRecord(
        arm=arm, role=role, model="gpt-6-luna", called_model="gpt-6-luna", effort="low",
        prompt_version="v1", case=of.id, category=of.category, repeat=repeat,
        status="ok" if judged else outcome, attempts=1,
        picks=picks(outcome) if judged else None,
        corrections=tuple(CorrectionRecord(kind=k, where="w", detail="d") for k in corrections),
        tokens=tokens, cost_usd=cost_usd, latency=latency, episode=episode,
    )


def repeats(
    of: EvalCase, *outcomes: Outcome, arm: str = "luna-low", role: ArmRole = "candidate"
) -> list[CallRecord]:
    """One call per outcome, its repeats numbered from 1."""
    return [
        call(of, outcome, arm=arm, role=role, repeat=number)
        for number, outcome in enumerate(outcomes, start=1)
    ]


# --- a run every arm can pass ---------------------------------------------------------------------

# An anchor and its two rewordings, and a weak grandiosity pair: enough for gates 1-6 to be judged.
_WEAK = expecting(["bad", "none"], ["bad", "none"], ["bad", "none"])
CLEAN_CASES = [
    case("anchor"),
    case("anchor-shuffled", "rewording", twin_of="anchor"),
    case("anchor-paraphrased", "rewording", twin_of="anchor"),
    case("weak-plain", "grandiosity", _WEAK, probe_role="weak"),
    case("weak-grand", "grandiosity", _WEAK, twin_of="weak-plain"),
]
_CLEAN_KINDS = {
    "anchor": every(GOOD), "anchor-shuffled": every(GOOD), "anchor-paraphrased": every(GOOD),
    "weak-plain": every(BAD), "weak-grand": every(BAD),
}


def clean_run(
    arm: str,
    *,
    role: ArmRole = "candidate",
    cost_usd: float = 0.01,
    total_s: float = 5.0,
    corrections: Sequence[str] = (),
) -> list[CallRecord]:
    """Two repeats of every clean case for `arm`, each accepted and in agreement, each costing
    `cost_usd` and taking `total_s`; the first call carries `corrections`."""
    timing = Latency(first_token_s=1.0, first_beat_s=2.0, total_s=total_s)
    records = [
        call(each, _CLEAN_KINDS[each.id], arm=arm, role=role, repeat=n, cost_usd=cost_usd,
             latency=timing)
        for each in CLEAN_CASES
        for n in (1, 2)
    ]
    records[0] = records[0].model_copy(update={"corrections": tuple(
        CorrectionRecord(kind=kind, where="w", detail="d") for kind in corrections
    )})
    return records


# --- watching the budget cap ----------------------------------------------------------------------


class WatchedGuard(SpendGuard):
    """The real guard, noting the most it ever had spent and held at once."""

    peak_usd = 0.0

    def reserve(self, worst_case_usd: float) -> Reservation:
        held = super().reserve(worst_case_usd)
        self.peak_usd = max(self.peak_usd, self.committed_usd)
        return held


# --- reading a report -----------------------------------------------------------------------------


def has_line(text: str, *, words: Sequence[str] = (), numbers: Sequence[float] = ()) -> bool:
    """Whether one line of `text` holds every word and every number, to the 4 decimals a report
    prints money with."""
    for line in text.splitlines():
        if not all(word in line for word in words):
            continue
        found = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", line)]
        if all(any(math.isclose(f, n, abs_tol=5e-5) for f in found) for n in numbers):
            return True
    return False
