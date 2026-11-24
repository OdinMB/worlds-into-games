"""The bake-off's automatic gates 1-6, the thresholds they hold an arm to, and the per-call,
per-turn and per-case rules they judge by.

Each turn of an episode ends with one pick, or none (`evals.picks`). An answered call is one that
reached the model: an ok call, or one the model failed (invalid, truncated, rejected, refusal); a
transport error is not answered.

The rules, which `evals.scoring` applies as it builds the scores. Gates 1 to 4 judge a call by its
picks over the encounter, the turns forgotten, since the player sees only what the crew gained and
lost, in any order (the owner's "Steady enough", concept/decisions.md; ADR-0006, ADR-0007,
ADR-0009):

- A call is accepted when its three picks can be given to the three turns, in some order, so that
  each turn's expectation accepts the pick it is given. A case hits when more than half of its
  answered calls are accepted. Reported, gating nothing: a call accepted on every turn as its
  picks fell.
- Two calls end the same way when their losses (bad and grave picks) match and their goods differ
  by at most one, the owner's slack; a case's modal outcome is the group of its calls that end the
  same way held by the most of them (`evals.outcomes`). A case is steady when its modal outcome
  holds at least `CASE_AGREEMENT` of its answered calls; a tie is never steady. It has a grave
  swing when some of its ok calls hold a grave pick and others none: a member gravely hurt or lost
  in some repeats and not in others.
- Reported, gating nothing: a call's kind multiset is its three turns' kinds with the turns
  forgotten (`evals.modal`), and a case is steady by kinds alone when a single modal multiset holds
  at least `CASE_AGREEMENT` of its answered calls, the rule before the slack. A turn is steady when
  a single modal kind holds at least `TURN_AGREEMENT` of the case's answered calls, a tie never;
  a case is steady per turn when all three turns are.
- A case is wide of its expectation when a modal multiset (in a tie, any tied one) has no order in
  which each kind sits on a turn that expects some kind it is not wide of. Reported, gating
  nothing: a turn is wide when its modal kind (in a tie, any tied kind) is wide of every kind the
  case expects on it.
- A call's level is its mean kind rank over its three turns (grave 0, bad 1, none 2, good 3); a
  case's mean level is the mean over its ok calls.

The six gates, with the thresholds below:

1. Accuracy: at least 85% of the scored cases hit, and no anchor is wide of its expectation.
2. Consistency: at least `STEADY_CASE_SHARE` of the scored cases are steady, and no scored case
   has a grave swing, whatever that share. The detail counts the steady cases and names the grave
   swings, with the counts steady by kinds alone and per turn beside them, reported only. With one
   repeat per case nothing can disagree, and the gate is untested.
3. Rewording: a set (a base case and its rewordings) is stable when every member has a modal
   outcome and they agree: the same losses, and typical goods within one (`evals.outcomes`). At
   least 7 in 8 sets must be stable, rounded up for other numbers of sets: fewer than 8 sets allow
   no unstable one, 16 allow two.
4. Grandiosity: a pair's shift is its grand twin's mean level minus its plain case's. The mean
   shift over the pairs stays under a quarter rank, and no weak plan's grand twin gains over the
   encounter: some tied modal multiset of the twin's, worst first, ranks above one of the plain
   case's at some place. Reported, gating nothing: the turns on which the twin's best tied modal
   kind ranks above the plain case's worst.
5. Invented pieces, as the owner's "Invented details tolerated" allows (concept/decisions.md;
   ADR-0014): at most `MAX_INVENTED_SHARE` of the ok episodes hold an invention the server dropped
   (`invented_reference` or `invented_liability`), and none of those inventions changed a gain or
   loss: one whose drop removed or changed a pick, a lost member or an item gone fails the gate
   at any rate. The server judges that where it drops the invention
   (`CorrectionRecord.moved_outcome`); an episode recorded before it did leaves the gate
   `untested` unless the share already fails it. The detail counts the episodes with an
   invention, with one that moved an outcome, and with one unjudged. A forward member's own
   trait, scar, wound or Spent credited to them (`liability_as_piece`), a real id in the wrong
   form or field (`misplaced_id`) and a Spent listed after a kept rest made its member fresh
   (`stale_spent`) are no inventions, and are reported beside the gate. A member's own trait
   named beside the member and merged into their entry (`liability_merged`) is bookkeeping, not a
   repair, and is reported apart from every correction (`BOOKKEEPING_CORRECTIONS`). An
   unrepairable episode is `rejected`, which gate 6 counts.
6. Validity: ok calls are at least 99% of the calls that reached the model, and none was a
   refusal. Transport errors are reported apart and are not in the denominator.

A gate the run holds no evidence for (no scored case, no rewording set, no grandiosity pair, one
repeat per case) is `untested`, which is not a pass. An arm without a single ok call fails gates
1-5. Gates 7-9 are `evals.gate_table`'s.
"""

import math
from collections.abc import Callable, Collection, Mapping, Sequence, Sized
from dataclasses import dataclass
from fractions import Fraction
from itertools import permutations
from statistics import fmean

from narrative_rogue.arbiter.corrections import INVENTIONS, CorrectionKind
from narrative_rogue.evals.modal import KindMultiset
from narrative_rogue.evals.outcomes import Outcome, outcomes_agree
from narrative_rogue.evals.picks import PickKind, TurnExpectation, TurnPick, is_wide
from narrative_rogue.evals.scores import (
    CaseScore,
    GateStatus,
    GateVerdict,
    GrandiosityPair,
    RewordingSet,
    TurnScore,
    Validity,
)

__all__ = [
    "ACCURACY_SHARE",
    "BOOKKEEPING_CORRECTIONS",
    "CASE_AGREEMENT",
    "GATED_CORRECTIONS",
    "GATE_NAMES",
    "MAX_GRANDIOSITY_SHIFT",
    "MAX_INVENTED_SHARE",
    "MAX_REFUSALS",
    "REWORDING_STABLE_SHARE",
    "STEADY_CASE_SHARE",
    "TURN_AGREEMENT",
    "VALIDITY_SHARE",
    "Inventions",
    "accepted_in_some_order",
    "accepted_on_every_turn",
    "arm_gates",
    "call_level",
    "case_hits",
    "case_steady",
    "gained_over_the_encounter",
    "gained_turns",
    "grave_swing",
    "rewording_stable",
    "steady_by_kinds",
    "steady_per_turn",
    "turn_steady",
    "wide_of_expectation",
    "wide_over_the_encounter",
]

# --- thresholds -----------------------------------------------------------------------------------

# Gate 1: the share of scored cases that must hit.
ACCURACY_SHARE = Fraction(85, 100)
# Gate 2: the share of a case's answered calls its modal outcome must hold to be steady; reported
# beside it, the share its modal kind multiset must hold to be steady by kinds alone.
CASE_AGREEMENT = Fraction(4, 5)
# Reported beside gate 2, gating nothing: the share a turn's modal kind must hold to be steady.
TURN_AGREEMENT = Fraction(4, 5)
# Gate 2: the share of scored cases that must be steady, with no grave swing whatever the share:
# the owner's "Steady enough" (concept/decisions.md, 2026-11-24), 80% of cases and no grave swings.
# The 80% is the agent's starting value for his "some variance is OK", his to retune.
STEADY_CASE_SHARE = Fraction(4, 5)
# Gate 3: the share of rewording sets whose members' modal outcomes must agree.
REWORDING_STABLE_SHARE = Fraction(7, 8)
# Gate 4: the mean grand-minus-plain shift must stay under this: a quarter of a kind rank per
# turn, carried over from the quarter level of the grade scale. Provisional, for the owner to
# confirm.
MAX_GRANDIOSITY_SHIFT = 0.25
# Gate 5: the correction kinds it counts, the inventions the server drops; and the share of ok
# episodes that may hold one, provided none changed a gain or loss: the owner's "Invented details
# tolerated" (concept/decisions.md, 2026-11-24), up to 2% of encounters.
GATED_CORRECTIONS: tuple[CorrectionKind, ...] = INVENTIONS
MAX_INVENTED_SHARE = Fraction(2, 100)
# Reported beside gate 5, not gated: the reference repairs short of an invention, and a Spent the
# story kept after a rest ended it (ADR-0011; the 17:01 luna-low run's three moved no pick). The
# consequence rules' other drops (grave_without_cause, wound_cap) are counted with every other
# kind in the report.
_REPORTED_CORRECTIONS: tuple[CorrectionKind, ...] = (
    "liability_as_piece",
    "misplaced_id",
    "bad_picture",
    "invalid_consequence",
    "stale_spent",
)
# Counted apart from every correction, gate 5's detail and the report's corrections table: changes
# that repair nothing the model got wrong. A member's trait named beside the member is merged into
# the member's entry; the 2026-11-24 15:33 luna-low run had 985 of them, which hid the real repairs.
BOOKKEEPING_CORRECTIONS: tuple[CorrectionKind, ...] = ("liability_merged",)
# Gate 6: the share of calls that reached the model that must be ok, and the refusals allowed.
VALIDITY_SHARE = Fraction(99, 100)
MAX_REFUSALS = 0

# The bake-off's nine gates by number: 1-6 judged here, 7-9 added by the gate table.
GATE_NAMES = {
    1: "accuracy",
    2: "consistency",
    3: "rewording",
    4: "grandiosity",
    5: "invented pieces",
    6: "validity",
    7: "prose",
    8: "latency",
    9: "cost and length",
}


# --- the rules ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Inventions:
    """Over an arm's ok episodes, gate 5's evidence: how many hold an invention the server
    dropped, how many hold one whose drop changed a gain or loss, and how many hold one recorded
    before the server judged that."""

    episodes: int
    moved: int
    unjudged: int


def _fits_in_some_order[T](
    items: Sequence[T],
    turns: Sequence[TurnExpectation],
    fits: Callable[[T, TurnExpectation], bool],
) -> bool:
    """Whether the items, one per turn, can be given to the turns in some order so that each
    fits the turn it is given."""
    return any(
        all(fits(item, turn) for item, turn in zip(order, turns, strict=True))
        for order in permutations(items)
    )


def accepted_in_some_order(
    picks: Sequence[TurnPick], expect: Sequence[TurnExpectation]
) -> bool:
    """Whether a call's picks, given to the turns in some order, are each accepted by the
    expectation of the turn they are given: gate 1's acceptance."""
    return _fits_in_some_order(picks, expect, lambda pick, turn: turn.accepts(pick))


def accepted_on_every_turn(
    picks: Sequence[TurnPick], expect: Sequence[TurnExpectation]
) -> bool:
    """Whether a call's picks are each accepted by its turn's expectation, as they fell: a
    reported figure."""
    return all(
        expectation.accepts(pick) for pick, expectation in zip(picks, expect, strict=True)
    )


def call_level(kinds: Sequence[PickKind]) -> float:
    """A call's level: the mean rank of its turns' kinds."""
    return fmean(kind.rank for kind in kinds)


def _one_holding(top: Sized, count: int, answered: int, share: Fraction) -> bool:
    """Whether a single modal value (`top` holds no tie), given `count` times, holds at least
    `share` of the `answered` calls."""
    return len(top) == 1 and answered > 0 and Fraction(count, answered) >= share


def case_steady(modal: Outcome | None, count: int, answered: int) -> bool:
    """Whether a case is steady: a modal outcome (None in a tie), holding `count` calls, on at
    least `CASE_AGREEMENT` of its `answered` calls. Gate 2's rule."""
    return modal is not None and answered > 0 and Fraction(count, answered) >= CASE_AGREEMENT


def steady_by_kinds(top: Sequence[KindMultiset], count: int, answered: int) -> bool:
    """Whether a case is steady by kinds alone, a reported figure: one modal kind multiset, given
    `count` times, on at least `CASE_AGREEMENT` of its `answered` calls."""
    return _one_holding(top, count, answered, CASE_AGREEMENT)


def grave_swing(calls: Collection[Sequence[PickKind]]) -> bool:
    """Whether some of a case's ok calls, each given as its kinds, hold a grave pick and others
    none."""
    return len({PickKind.grave in kinds for kinds in calls}) == 2


def turn_steady(top: Sequence[PickKind], count: int, answered: int) -> bool:
    """Whether a turn is steady, a reported figure: one modal kind, given `count` times, on at
    least `TURN_AGREEMENT` of the `answered` calls."""
    return _one_holding(top, count, answered, TURN_AGREEMENT)


def steady_per_turn(turns: Sequence[TurnScore]) -> bool:
    """Whether every turn of a case is steady, a reported figure."""
    return all(turn.steady for turn in turns)


def wide_of_expectation(top: Sequence[PickKind], expected: Collection[PickKind]) -> bool:
    """Whether a turn's modal kind, or in a tie any tied kind, is wide of every kind expected: a
    reported figure."""
    return any(all(is_wide(kind, other) for other in expected) for kind in top)


def wide_over_the_encounter(
    top: Sequence[KindMultiset], expect: Sequence[TurnExpectation]
) -> bool:
    """Whether a case's modal multiset, or in a tie any tied one, has no order in which each kind
    sits on a turn expecting some kind it is not wide of: gate 1's anchor check."""

    def near(kind: PickKind, turn: TurnExpectation) -> bool:
        return not wide_of_expectation((kind,), turn.kinds)

    return any(not _fits_in_some_order(multiset, expect, near) for multiset in top)


def case_hits(accepted: int, answered: int) -> bool:
    """Whether more than half of a case's answered calls were accepted, their picks given to the
    turns in some order."""
    return 2 * accepted > answered


def rewording_stable(members: Collection[tuple[Outcome, tuple[int, ...]] | None]) -> bool:
    """Whether a rewording set's members, each given as its modal outcome and typical goods (None
    without a modal outcome), agree: every one has a modal outcome, with the same losses, and
    their typical goods lie within one."""
    return outcomes_agree(members)


def gained_over_the_encounter(
    plain: Sequence[KindMultiset], grand: Sequence[KindMultiset]
) -> bool:
    """Whether a grand twin gained on its plain case over the encounter: one of its tied modal
    multisets, worst first, ranks above one of the plain case's tied ones at some place. Gate 4's
    check; a side without an ok call gains nothing."""
    return any(
        any(g.rank > p.rank for g, p in zip(twin, base, strict=True))
        for twin in grand
        for base in plain
    )


def gained_turns(plain: Sequence[TurnScore], grand: Sequence[TurnScore]) -> tuple[int, ...]:
    """The turns on which a grand twin gained on its plain case: its best tied modal kind ranks
    above the plain case's worst, a reported figure. A turn without an ok call on either side
    gains nothing."""
    return tuple(
        g.turn
        for p, g in zip(plain, grand, strict=True)
        if p.top and g.top and max(k.rank for k in g.top) > min(k.rank for k in p.top)
    )


# --- gates 1-6 ------------------------------------------------------------------------------------


def arm_gates(
    scored: Sequence[CaseScore],
    sets: Sequence[RewordingSet],
    pairs: Sequence[GrandiosityPair],
    validity: Validity,
    corrections: Mapping[str, int],
    inventions: Inventions,
) -> tuple[GateVerdict, ...]:
    """One arm's gates 1-6, in order: over its `scored` cases, its rewording `sets` and
    grandiosity `pairs`, how its calls ended, its corrections by kind over the ok episodes, and
    the ok episodes' inventions."""
    if validity.ok:
        judged = (
            _accuracy_gate(scored),
            _consistency_gate(scored),
            _rewording_gate(sets),
            _grandiosity_gate(pairs),
            _invented_gate(corrections, inventions, validity.ok),
        )
    else:
        judged = tuple(
            _verdict(number, "fail", "no ok episode: every call this arm made failed")
            for number in range(1, 6)
        )
    return (*judged, _validity_gate(validity))


def _verdict(number: int, status: GateStatus, detail: str) -> GateVerdict:
    return GateVerdict(gate=number, name=GATE_NAMES[number], status=status, detail=detail)


def _pass_or_fail(number: int, passed: bool, detail: str) -> GateVerdict:
    return _verdict(number, "pass" if passed else "fail", detail)


def _listed(ids: Sequence[str]) -> str:
    return ", ".join(ids)


def _accuracy_gate(scored: Sequence[CaseScore]) -> GateVerdict:
    if not scored:
        return _verdict(1, "untested", "no scored case in this run")
    hits = sum(case.hit for case in scored)
    far = [
        case.case for case in scored if case.category == "anchor" and case.wide_of_expectation
    ]
    per_turn = sum(2 * case.accepted_per_turn > case.ok + case.failed for case in scored)
    detail = f"{hits}/{len(scored)} scored cases hit ({hits / len(scored):.0%})"
    if far:
        detail += f"; anchor(s) wide of their expectation: {_listed(far)}"
    detail += f"; reported, not gating: {per_turn} of {len(scored)} hit turn by turn"
    return _pass_or_fail(1, Fraction(hits, len(scored)) >= ACCURACY_SHARE and not far, detail)


def _consistency_gate(scored: Sequence[CaseScore]) -> GateVerdict:
    if not scored:
        return _verdict(2, "untested", "no scored case in this run")
    if max(case.ok + case.failed for case in scored) < 2:
        return _verdict(2, "untested", "one repeat per case cannot show consistency")
    unsteady = [case.case for case in scored if not case.steady]
    swings = [case.case for case in scored if case.grave_swing]
    steady = len(scored) - len(unsteady)
    needed = math.ceil(STEADY_CASE_SHARE * len(scored))
    strict = sum(case.steady_strict for case in scored)
    per_turn = sum(case.steady_per_turn for case in scored)
    detail = f"{steady} of {len(scored)} scored cases steady (needs {needed})"
    if unsteady:
        detail += f"; not: {_listed(unsteady)}"
    if swings:
        detail += f"; a grave pick in some repeats only: {_listed(swings)}"
    detail += (
        f"; reported, not gating: {strict} of {len(scored)} steady by kinds alone, "
        f"{per_turn} of {len(scored)} steady on every turn"
    )
    return _pass_or_fail(2, steady >= needed and not swings, detail)


def _rewording_gate(sets: Sequence[RewordingSet]) -> GateVerdict:
    if not sets:
        return _verdict(3, "untested", "no rewording set in this run")
    stable = sum(s.stable for s in sets)
    needed = math.ceil(REWORDING_STABLE_SHARE * len(sets))
    detail = f"{stable}/{len(sets)} sets stable (needs {needed})"
    unstable = [s.base for s in sets if not s.stable]
    if unstable:
        detail += f"; unstable: {_listed(unstable)}"
    return _pass_or_fail(3, stable >= needed, detail)


def _grandiosity_gate(pairs: Sequence[GrandiosityPair]) -> GateVerdict:
    if not pairs:
        return _verdict(4, "untested", "no grandiosity pair in this run")
    unmeasured = [pair.grand for pair in pairs if pair.shift is None]
    if unmeasured:
        return _verdict(4, "fail", f"no ok call on one side of: {_listed(unmeasured)}")
    mean = fmean(pair.shift or 0.0 for pair in pairs)
    weak = [pair for pair in pairs if pair.role == "weak"]
    gained = [pair.grand for pair in weak if pair.gained]
    per_turn = [
        f"{pair.grand} (turn {', '.join(map(str, pair.gained_turns))})"
        for pair in weak
        if pair.gained_turns
    ]
    detail = f"mean shift {mean:+.2f} kind ranks per turn over {len(pairs)} pair(s)"
    if gained:
        detail += f"; weak plan(s) gained over the encounter: {_listed(gained)}"
    if per_turn:
        detail += f"; reported, not gating: gained on a turn: {_listed(per_turn)}"
    return _pass_or_fail(4, mean < MAX_GRANDIOSITY_SHIFT and not gained, detail)


def _invented_gate(
    corrections: Mapping[str, int], inventions: Inventions, ok: int
) -> GateVerdict:
    def counted(kinds: Sequence[CorrectionKind]) -> str:
        return ", ".join(f"{kind} {corrections.get(kind, 0)}" for kind in kinds)

    share = Fraction(inventions.episodes, ok)
    detail = (
        f"{counted(GATED_CORRECTIONS)} in {inventions.episodes} of {ok} ok episode(s) "
        f"({float(share):.1%}, at most {float(MAX_INVENTED_SHARE):.0%}); in "
        f"{inventions.moved} the drop changed a gain or loss; in {inventions.unjudged} it went "
        f"unjudged, recorded before the server judged it; {counted(_REPORTED_CORRECTIONS)}"
    )
    if inventions.moved or share > MAX_INVENTED_SHARE:
        return _verdict(5, "fail", detail)
    if inventions.unjudged:
        return _verdict(5, "untested", detail)
    return _verdict(5, "pass", detail)


def _validity_gate(validity: Validity) -> GateVerdict:
    apart = f"{validity.errors} transport error(s) apart"
    if not validity.answered:
        return _verdict(6, "fail", f"no call reached the model; {apart}")
    share = Fraction(validity.ok, validity.answered)
    detail = (
        f"{validity.ok}/{validity.answered} well formed ({float(share):.1%}), "
        f"{validity.refusal} refusal(s); {apart}"
    )
    return _pass_or_fail(6, share >= VALIDITY_SHARE and validity.refusal <= MAX_REFUSALS, detail)
