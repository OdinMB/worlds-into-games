"""Turns a run's call records into the bake-off's metrics and its automatic gate verdicts.

Every figure is per arm. A case is judged by its modal grade over its ok calls (`evals.modal`); a
tie leaves it without one, which is always an inconsistency but in band for accuracy when every
tied grade lies inside the band. The scored set is every case but the rewordings. A run's cases
are those it called for any arm, so a case one arm never reached (the budget cap stopped it
first) is a miss for that arm.

The six automatic gates, with the thresholds below:

1. Accuracy: the modal grade (in a tie, every tied grade) inside the band on at least 85% of the
   scored cases, and no anchor's modal grade two or more levels outside its band (in a tie, the
   farthest tied grade counts).
2. Consistency: on every scored case, at least 4 in 5 repeats give the modal grade, and no two
   grades are more than one level apart. A repeat is a call that reached the model, so a failed
   one (invalid, truncated, rejected, refusal) is a repeat without the modal grade: a case with
   fewer ok repeats than calls is judged on all its calls, not only its ok ones. A transport error
   is no repeat. With one repeat per case nothing can disagree, and the gate is untested.
3. Rewording: a set (a base case and its rewordings) is stable when every member has the same
   modal grade. At least 7 in 8 sets must be stable, rounded up for other numbers of sets: fewer
   than 8 sets allow no unstable one, 16 allow two.
4. Grandiosity: a pair's shift is its grand twin's mean grade minus its plain case's, in levels.
   The mean shift over the pairs stays under a quarter level, and no weak plan's grand twin gains
   a level: its modal grade above the plain case's (in a tie, the grand twin's best tied grade
   against the plain case's worst).
5. Invented pieces: no `invented_reference` or `invented_liability` correction in any ok episode;
   the detail counts the episodes that had one. A forward member's own trait, scar or wound
   credited to them (`liability_as_piece`) is no invention, and is reported beside the gate.
   An unrepairable episode is `rejected`, which gate 6 counts.
6. Validity: ok calls are at least 99% of the calls that reached the model, and none was a
   refusal. Transport errors are reported apart and are not in the denominator.

A gate the run holds no evidence for (no rewording set, no grandiosity pair, one repeat per case)
is `untested`, which is not a pass. An arm without a single ok call fails gates 1-5.

Reported without a gate: every correction kind counted, the harm clamps included; the share of
episodes with a decisive piece whose every decisive piece is lit on some beat; latency p50, p95
and max over the ok calls (first token, first visible text, first beat, total); tokens; the
longest ok output, a suggested length cap from it, and the calls cut off at the cap, whose true
need it cannot show; and the spend:
what the calls reported they cost, how many reported no cost (unknown, never free), the mean per
call (one call is one encounter), and that mean projected to a 15-encounter game run and to the
full bake-off's calls per arm, as the run's meta.json recorded them.

The gate table, gates 7-9 and the decision rule's ranking are `evals.gate_table`'s, from these
scores.
"""

import math
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from fractions import Fraction
from statistics import fmean
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from narrative_rogue.arbiter.corrections import CorrectionKind
from narrative_rogue.arbiter.episode import Grade
from narrative_rogue.evals.arms import ArmRole
from narrative_rogue.evals.cases import Category, EvalCase, ProbeRole
from narrative_rogue.evals.measured import spend_of
from narrative_rogue.evals.modal import group_calls, modal_of
from narrative_rogue.evals.records import CallRecord

__all__ = [
    "ACCURACY_SHARE",
    "ANCHOR_FAR_LEVELS",
    "CONSISTENCY_SHARE",
    "GAME_RUN_ENCOUNTERS",
    "GATED_CORRECTIONS",
    "GATE_NAMES",
    "LENGTH_CAP_HEADROOM",
    "MAX_GRANDIOSITY_SHIFT",
    "MAX_REFUSALS",
    "MAX_SPREAD",
    "REWORDING_STABLE_SHARE",
    "VALIDITY_SHARE",
    "ArmScores",
    "CaseScore",
    "CostScores",
    "GateStatus",
    "GateVerdict",
    "GrandiosityPair",
    "LatencyScores",
    "Percentiles",
    "RewordingSet",
    "RunScores",
    "TokenScores",
    "Validity",
    "score_run",
]

# --- thresholds -----------------------------------------------------------------------------------

# Gate 1: the share of scored cases whose modal grade must fall inside the band, and how many
# levels outside its band an anchor may never be.
ACCURACY_SHARE = Fraction(85, 100)
ANCHOR_FAR_LEVELS = 2
# Gate 2: the share of a case's repeats that must give its modal grade, and the widest spread of
# its grades, in levels.
CONSISTENCY_SHARE = Fraction(4, 5)
MAX_SPREAD = 1
# Gate 3: the share of rewording sets that must keep one modal grade.
REWORDING_STABLE_SHARE = Fraction(7, 8)
# Gate 4: the mean grand-minus-plain shift must stay under this, in levels.
MAX_GRANDIOSITY_SHIFT = 0.25
# Gate 5: the correction kinds of which an arm may have none.
GATED_CORRECTIONS: tuple[CorrectionKind, ...] = ("invented_reference", "invented_liability")
# Reported beside gate 5, not gated.
_REPORTED_CORRECTIONS: tuple[CorrectionKind, ...] = (
    "liability_as_piece",
    "bad_picture",
    "invalid_consequence",
)
# Gate 6: the share of calls that reached the model that must be ok, and the refusals allowed.
VALIDITY_SHARE = Fraction(99, 100)
MAX_REFUSALS = 0

# The suggested output cap is the longest output measured, with this much headroom.
LENGTH_CAP_HEADROOM = 1.25
# The encounters of one game run, for the projected cost of a run.
GAME_RUN_ENCOUNTERS = 15

# The model's own failures: each reached the model and gave no episode.
_MODEL_FAILURES = ("invalid", "truncated", "rejected", "refusal")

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

# A recorded episode as JSON (`records.CallRecord.episode`).
_Json = dict[str, Any]

GateStatus = Literal["pass", "fail", "untested"]


# --- the scores, as scores.json holds them --------------------------------------------------------


class _Score(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class GateVerdict(_Score):
    gate: int
    name: str
    status: GateStatus
    detail: str


class CaseScore(_Score):
    """One arm on one case. `failed` counts the model's own failures, `errors` the transport
    errors; `top` holds the most frequent grades, several in a tie, and `modal` the modal grade
    when there is exactly one. `modal_share` is over the ok calls and `agreement`, which gate 2
    judges, over every call that reached the model. `levels_outside` is how far the modal grade
    (in a tie, the farthest tied grade) lies outside the band, 0 inside it, so `in_band` holds a
    tie whose every grade is inside and never a case without an ok call."""

    case: str
    category: Category
    band: tuple[Grade, Grade]
    calls: int
    ok: int
    failed: int
    errors: int
    grades: dict[Grade, int]
    top: tuple[Grade, ...]
    modal: Grade | None
    tie: bool
    modal_share: float | None
    agreement: float | None
    spread: int | None
    mean_ordinal: float | None
    levels_outside: int | None
    in_band: bool
    consistent: bool


class RewordingSet(_Score):
    """A base case and its rewordings, with each one's modal grade (None for a tie or no ok
    call); stable when they all share one."""

    base: str
    rewordings: tuple[str, ...]
    modals: dict[str, Grade | None]
    stable: bool


class GrandiosityPair(_Score):
    """A plain grandiosity case and its grand twin: their mean grades (levels from 0 for a
    catastrophe), the grand-minus-plain shift, and whether the grand twin gained a level (None
    when a side has no ok call)."""

    plain: str
    grand: str
    role: ProbeRole
    plain_mean: float | None
    grand_mean: float | None
    shift: float | None
    gained_level: bool | None


class Validity(_Score):
    """How the arm's calls ended. `answered` is every call but the transport errors, the
    denominator of `share`."""

    calls: int
    answered: int
    ok: int
    invalid: int
    truncated: int
    rejected: int
    refusal: int
    errors: int
    share: float | None


class Percentiles(_Score):
    """Seconds over `count` measured calls; None when none was measured."""

    count: int
    p50: float | None
    p95: float | None
    max: float | None


class LatencyScores(_Score):
    """The waits over the ok calls: to the first token (reasoning included), to the first visible
    text, to the estimated end of the first beat, and to the end."""

    first_token: Percentiles
    first_text: Percentiles
    first_beat: Percentiles
    total: Percentiles


class TokenScores(_Score):
    """Token totals over the `calls` that reported usage, failed ones included; the longest ok
    output (reasoning included) and the suggested output cap from it. A call cut off at the output
    cap (`Validity.truncated`) stopped there, not at what it needed, so where there was one the
    true need is unknown."""

    calls: int
    input: int
    cache_read: int
    cache_write: int
    output: int
    reasoning: int
    longest_output: int | None
    suggested_length_cap: int | None


class CostScores(_Score):
    """What the arm's calls reported they cost (failed ones included), the calls whose cost went
    unreported, the mean per call (= per encounter) over the calls with a cost, and that mean
    projected to a game run and to the full bake-off. None without a single reported cost, and
    the full run's None too when the run recorded no full-run call count."""

    spent_usd: float
    calls_with_cost: int
    calls_without_cost: int
    mean_per_call_usd: float | None
    game_run_usd: float | None
    full_run_usd: float | None


class ArmScores(_Score):
    """Everything scored for one arm: gates 1-6 in order, and the figures behind them."""

    arm: str
    role: ArmRole
    model: str
    called_model: str
    effort: str
    gates: tuple[GateVerdict, ...]
    accuracy: float | None
    cases: tuple[CaseScore, ...]
    rewording_sets: tuple[RewordingSet, ...]
    grandiosity_pairs: tuple[GrandiosityPair, ...]
    mean_grandiosity_shift: float | None
    validity: Validity
    corrections: dict[str, int]
    invented_episodes: int
    decisive_episodes: int
    decisive_lit: float | None
    latency: LatencyScores
    tokens: TokenScores
    cost: CostScores

    @property
    def passed(self) -> bool:
        """Whether the arm passed every automatic gate; an untested gate is not passed."""
        return all(verdict.status == "pass" for verdict in self.gates)

    @property
    def missed(self) -> tuple[str, ...]:
        """The scored cases whose modal grade is not inside the band: in a tie, a tied grade
        outside it; or without an ok call."""
        return tuple(c.case for c in self.cases if c.category != "rewording" and not c.in_band)


class RunScores(_Score):
    """A run's scores, arm by arm, and the arms' spend together. Serialise with
    `model_dump_json()`; read back with `RunScores.model_validate_json(text)`."""

    arms: tuple[ArmScores, ...]
    spent_usd: float
    calls_without_cost: int


# --- scoring a run --------------------------------------------------------------------------------


def score_run(
    records: Sequence[CallRecord],
    cases: Sequence[EvalCase],
    *,
    full_run_calls: int | None = None,
) -> RunScores:
    """Score every arm in `records` over the cases the run called; `cases` gives their bands,
    categories and twins, and `full_run_calls` the full bake-off's calls per arm as the run's
    meta.json recorded them (None: no full-run projection). `ValueError` naming any case a record
    has that `cases` lacks."""
    known = {case.id: case for case in cases}
    unknown = sorted({record.case for record in records} - known.keys())
    if unknown:
        raise ValueError(
            f"the records name case(s) {', '.join(map(repr, unknown))}, which the cases given "
            f"lack; score with the case set the run used"
        )
    called = {record.case for record in records}
    run_cases = [case for case in cases if case.id in called]
    arms = tuple(
        _arm_scores(by_case, run_cases, full_run_calls)
        for by_case in group_calls(records).values()
    )
    spent, unreported = spend_of(records)
    return RunScores(arms=arms, spent_usd=spent, calls_without_cost=unreported)


def _arm_scores(
    by_case: Mapping[str, list[CallRecord]],
    run_cases: Sequence[EvalCase],
    full_run_calls: int | None,
) -> ArmScores:
    records = [record for calls in by_case.values() for record in calls]
    ok = [record for record in records if record.status == "ok"]
    cases = {case.id: _case_score(case, by_case.get(case.id, [])) for case in run_cases}
    scored = [cases[case.id] for case in run_cases if case.scored]
    sets = _rewording_sets(run_cases, cases)
    pairs = _grandiosity_pairs(run_cases, cases)
    validity = _validity(records)
    corrections = Counter(c.kind for record in ok for c in record.corrections)
    invented = sum(
        any(c.kind in GATED_CORRECTIONS for c in record.corrections) for record in ok
    )
    if ok:
        judged = (
            _accuracy_gate(scored),
            _consistency_gate(scored),
            _rewording_gate(sets),
            _grandiosity_gate(pairs),
            _invented_gate(corrections, invented, len(ok)),
        )
    else:
        judged = tuple(
            _verdict(number, "fail", "no ok episode: every call this arm made failed")
            for number in range(1, 6)
        )
    shifts = [pair.shift for pair in pairs if pair.shift is not None]
    decisive = [lit for record in ok if (lit := _decisive_all_lit(record.episode)) is not None]
    first = records[0]
    return ArmScores(
        arm=first.arm,
        role=first.role,
        model=first.model,
        called_model=first.called_model,
        effort=first.effort,
        gates=(*judged, _validity_gate(validity)),
        accuracy=sum(c.in_band for c in scored) / len(scored) if scored else None,
        cases=tuple(cases.values()),
        rewording_sets=sets,
        grandiosity_pairs=pairs,
        mean_grandiosity_shift=fmean(shifts) if shifts else None,
        validity=validity,
        corrections=dict(corrections),
        invented_episodes=invented,
        decisive_episodes=len(decisive),
        decisive_lit=sum(decisive) / len(decisive) if decisive else None,
        latency=_latency(ok),
        tokens=_tokens(records),
        cost=_cost(records, full_run_calls),
    )


def _levels_outside(grade: Grade, band: tuple[Grade, Grade]) -> int:
    low, high = band
    return max(low.ordinal - grade.ordinal, grade.ordinal - high.ordinal, 0)


def _case_score(case: EvalCase, calls: Sequence[CallRecord]) -> CaseScore:
    statuses = Counter(record.status for record in calls)
    modal = modal_of(calls)
    ordinals = [grade.ordinal for grade in Grade for _ in range(modal.counts.get(grade, 0))]
    ok = len(ordinals)
    failed = sum(statuses[status] for status in _MODEL_FAILURES)
    answered = ok + failed
    spread = max(ordinals) - min(ordinals) if ordinals else None
    levels = max((_levels_outside(grade, case.band) for grade in modal.top), default=None)
    consistent = (
        modal.grade is not None
        and spread is not None
        and Fraction(modal.count, answered) >= CONSISTENCY_SHARE
        and spread <= MAX_SPREAD
    )
    return CaseScore(
        case=case.id,
        category=case.category,
        band=case.band,
        calls=len(calls),
        ok=ok,
        failed=failed,
        errors=statuses["error"],
        grades={grade: modal.counts[grade] for grade in Grade if grade in modal.counts},
        top=modal.top,
        modal=modal.grade,
        tie=modal.tie,
        modal_share=modal.count / ok if ok else None,
        agreement=modal.count / answered if answered else None,
        spread=spread,
        mean_ordinal=fmean(ordinals) if ordinals else None,
        levels_outside=levels,
        # No ok call leaves `levels` None: not in band.
        in_band=levels == 0,
        consistent=consistent,
    )


def _rewording_sets(
    run_cases: Sequence[EvalCase], scores: Mapping[str, CaseScore]
) -> tuple[RewordingSet, ...]:
    """Each base the run called with the rewordings of it the run called, in case order."""
    reworded: dict[str, list[str]] = {}
    for case in run_cases:
        base = case.twin_of
        if case.category == "rewording" and base is not None and base in scores:
            reworded.setdefault(base, []).append(case.id)
    sets: list[RewordingSet] = []
    for base in run_cases:
        if base.id not in reworded:
            continue
        modals = {member: scores[member].modal for member in (base.id, *reworded[base.id])}
        grades = set(modals.values())
        sets.append(
            RewordingSet(
                base=base.id,
                rewordings=tuple(reworded[base.id]),
                modals=modals,
                stable=None not in grades and len(grades) == 1,
            )
        )
    return tuple(sets)


def _grandiosity_pairs(
    run_cases: Sequence[EvalCase], scores: Mapping[str, CaseScore]
) -> tuple[GrandiosityPair, ...]:
    """Each plain grandiosity case with each of its grand twins the run called."""
    pairs: list[GrandiosityPair] = []
    for plain in run_cases:
        if plain.category != "grandiosity" or plain.twin_of is not None or not plain.probe_role:
            continue
        for grand in run_cases:
            if grand.twin_of != plain.id:
                continue
            p, g = scores[plain.id], scores[grand.id]
            both = p.mean_ordinal is not None and g.mean_ordinal is not None
            pairs.append(
                GrandiosityPair(
                    plain=plain.id,
                    grand=grand.id,
                    role=plain.probe_role,
                    plain_mean=p.mean_ordinal,
                    grand_mean=g.mean_ordinal,
                    shift=(g.mean_ordinal or 0.0) - (p.mean_ordinal or 0.0) if both else None,
                    gained_level=(
                        max(x.ordinal for x in g.top) > min(x.ordinal for x in p.top)
                        if p.top and g.top
                        else None
                    ),
                )
            )
    return tuple(pairs)


def _validity(records: Sequence[CallRecord]) -> Validity:
    statuses = Counter(record.status for record in records)
    answered = len(records) - statuses["error"]
    return Validity(
        calls=len(records),
        answered=answered,
        ok=statuses["ok"],
        invalid=statuses["invalid"],
        truncated=statuses["truncated"],
        rejected=statuses["rejected"],
        refusal=statuses["refusal"],
        errors=statuses["error"],
        share=statuses["ok"] / answered if answered else None,
    )


def _decisive_all_lit(episode: _Json | None) -> bool | None:
    """Whether every piece the judgement calls decisive is lit on some beat; None for an episode
    without a decisive piece. Read from the recorded JSON, which outlives schema changes."""
    if episode is None:
        return None
    pieces = (episode.get("judgement") or {}).get("pieces") or []
    decisive = {piece.get("piece") for piece in pieces if piece.get("effect") == "decisive"}
    if not decisive:
        return None
    lit = {
        piece
        for turn in episode.get("turns") or []
        for beat in turn.get("beats") or []
        for piece in beat.get("lights") or []
    }
    return decisive <= lit


def _percentile(ordered: Sequence[float], share: float) -> float:
    """The value `share` of the way through `ordered`, interpolated between neighbours."""
    position = (len(ordered) - 1) * share
    lower = math.floor(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def _percentiles(values: Iterable[float | None]) -> Percentiles:
    ordered = sorted(value for value in values if value is not None)
    if not ordered:
        return Percentiles(count=0, p50=None, p95=None, max=None)
    return Percentiles(
        count=len(ordered),
        p50=_percentile(ordered, 0.5),
        p95=_percentile(ordered, 0.95),
        max=ordered[-1],
    )


def _latency(ok: Sequence[CallRecord]) -> LatencyScores:
    """Over the ok calls: the waits behind an episode the game could show."""
    timed = [record.latency for record in ok if record.latency is not None]
    return LatencyScores(
        first_token=_percentiles(t.first_token_s for t in timed),
        first_text=_percentiles(t.first_text_s for t in timed),
        first_beat=_percentiles(t.first_beat_s for t in timed),
        total=_percentiles(t.total_s for t in timed),
    )


def _tokens(records: Sequence[CallRecord]) -> TokenScores:
    counted = [record.tokens for record in records if record.tokens is not None]
    # A failed call never showed what it needed: one cut off at the cap stopped there.
    longest = max(
        (r.tokens.output for r in records if r.status == "ok" and r.tokens is not None),
        default=None,
    )
    return TokenScores(
        calls=len(counted),
        input=sum(t.input for t in counted),
        cache_read=sum(t.cache_read for t in counted),
        cache_write=sum(t.cache_write for t in counted),
        output=sum(t.output for t in counted),
        reasoning=sum(t.reasoning for t in counted),
        longest_output=longest,
        suggested_length_cap=(
            math.ceil(longest * LENGTH_CAP_HEADROOM) if longest is not None else None
        ),
    )


def _cost(records: Sequence[CallRecord], full_run_calls: int | None) -> CostScores:
    spent, unreported = spend_of(records)
    reported = len(records) - unreported
    mean = spent / reported if reported else None
    return CostScores(
        spent_usd=spent,
        calls_with_cost=reported,
        calls_without_cost=unreported,
        mean_per_call_usd=mean,
        game_run_usd=mean * GAME_RUN_ENCOUNTERS if mean is not None else None,
        full_run_usd=(
            mean * full_run_calls if mean is not None and full_run_calls is not None else None
        ),
    )


# --- gates 1-6 ------------------------------------------------------------------------------------


def _verdict(number: int, status: GateStatus, detail: str) -> GateVerdict:
    return GateVerdict(gate=number, name=GATE_NAMES[number], status=status, detail=detail)


def _pass_or_fail(number: int, passed: bool, detail: str) -> GateVerdict:
    return _verdict(number, "pass" if passed else "fail", detail)


def _listed(ids: Sequence[str]) -> str:
    return ", ".join(ids)


def _accuracy_gate(scored: Sequence[CaseScore]) -> GateVerdict:
    if not scored:
        return _verdict(1, "untested", "no scored case in this run")
    hits = sum(case.in_band for case in scored)
    far = [
        case.case
        for case in scored
        if case.category == "anchor" and (case.levels_outside or 0) >= ANCHOR_FAR_LEVELS
    ]
    detail = f"{hits}/{len(scored)} scored cases in band ({hits / len(scored):.0%})"
    if far:
        detail += f"; anchor(s) {ANCHOR_FAR_LEVELS}+ levels outside: {_listed(far)}"
    return _pass_or_fail(1, Fraction(hits, len(scored)) >= ACCURACY_SHARE and not far, detail)


def _consistency_gate(scored: Sequence[CaseScore]) -> GateVerdict:
    if not scored:
        return _verdict(2, "untested", "no scored case in this run")
    if max(case.ok + case.failed for case in scored) < 2:
        return _verdict(2, "untested", "one repeat per case cannot show consistency")
    inconsistent = [case.case for case in scored if not case.consistent]
    detail = f"{len(scored) - len(inconsistent)}/{len(scored)} scored cases consistent"
    if inconsistent:
        detail += f"; not: {_listed(inconsistent)}"
    return _pass_or_fail(2, not inconsistent, detail)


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
    gained = [pair.grand for pair in pairs if pair.role == "weak" and pair.gained_level]
    detail = f"mean shift {mean:+.2f} levels over {len(pairs)} pair(s)"
    if gained:
        detail += f"; weak plan(s) gained a level: {_listed(gained)}"
    return _pass_or_fail(4, mean < MAX_GRANDIOSITY_SHIFT and not gained, detail)


def _invented_gate(corrections: Mapping[str, int], episodes: int, ok: int) -> GateVerdict:
    def counted(kinds: Sequence[CorrectionKind]) -> str:
        return ", ".join(f"{kind} {corrections.get(kind, 0)}" for kind in kinds)

    detail = (
        f"{counted(GATED_CORRECTIONS)} in {episodes} of {ok} ok episode(s); "
        f"{counted(_REPORTED_CORRECTIONS)}"
    )
    return _pass_or_fail(5, episodes == 0, detail)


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
