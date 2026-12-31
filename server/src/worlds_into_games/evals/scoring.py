"""Turns a run's call records into the bake-off's scores (`evals.scores`), with gates 1-6 judged by
`evals.gates`.

Every figure is per arm. A case is scored over the encounter and turn by turn: the outcomes its ok
calls ended the encounter with under the owner's one-gain slack (`evals.outcomes`), the kind
multisets they ended it with and the kinds they ended each turn with (`evals.modal`), and whether
its expectation accepts each call's picks in some order of the turns, and as they fell
(`evals.picks`); `evals.gates` says what of those makes a case hit, steady, swing grave or wide,
and what is reported by kinds alone and turn by turn. The scored set is every case but the
rewordings. A run's cases are those it called for any arm, so a case one arm never reached (the
budget cap stopped it first) is a miss for that arm.

Reported without a gate: every correction kind counted, the consequence rules' drops included; the
crossings the eval's own tables doubt, when the run's encounters are given (`evals.crossings`); the
share of episodes with a decisive piece whose every decisive piece is lit on some beat; latency
p50, p95 and max over the ok calls (first token, first visible text, first beat, total); tokens;
the longest ok output, a suggested length cap from it, and the calls cut off at the cap, whose true
need it cannot show; and the spend: what the calls reported they cost, how many reported no cost
(unknown, never free), the mean per call (one call is one encounter), and that mean projected to a
15-encounter game run and to the full bake-off's calls per arm, as the run's meta.json recorded
them.

The gate table, gates 7-9 and the decision rule's ranking are `evals.gate_table`'s, from these
scores.
"""

import math
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from statistics import fmean
from typing import Any

from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.evals.cases import EvalCase
from worlds_into_games.evals.crossings import Crossings, crossings_in
from worlds_into_games.evals.gates import (
    GATED_CORRECTIONS,
    Inventions,
    accepted_in_some_order,
    accepted_on_every_turn,
    arm_gates,
    call_level,
    case_hits,
    case_steady,
    gained_over_the_encounter,
    gained_turns,
    grave_swing,
    rewording_stable,
    steady_by_kinds,
    steady_per_turn,
    turn_steady,
    wide_of_expectation,
    wide_over_the_encounter,
)
from worlds_into_games.evals.measured import spend_of
from worlds_into_games.evals.modal import (
    KindMultiset,
    Modal,
    group_calls,
    multiset_modal,
    turn_modals,
)
from worlds_into_games.evals.outcomes import outcome_modal
from worlds_into_games.evals.picks import KIND_ORDER, PickKind, TurnExpectation
from worlds_into_games.evals.records import CallRecord
from worlds_into_games.evals.scores import (
    ArmScores,
    CaseScore,
    CostScores,
    CrossingMeasures,
    GrandiosityPair,
    LatencyScores,
    MultisetCount,
    Percentiles,
    RewordingSet,
    RunScores,
    TokenScores,
    TurnScore,
    Validity,
)

__all__ = ["GAME_RUN_ENCOUNTERS", "LENGTH_CAP_HEADROOM", "score_run"]

# The suggested output cap is the longest output measured, with this much headroom.
LENGTH_CAP_HEADROOM = 1.25
# The encounters of one full-length run, for its projected cost: the length the owner's limits are
# written for (concept/decisions.md), not today's road (`run.roll.ROAD_LENGTH`).
GAME_RUN_ENCOUNTERS = 15

# The model's own failures: each reached the model and gave no episode.
_MODEL_FAILURES = ("invalid", "truncated", "rejected", "refusal")

# A recorded episode as JSON (`records.CallRecord.episode`).
_Json = dict[str, Any]


def score_run(
    records: Sequence[CallRecord],
    cases: Sequence[EvalCase],
    *,
    full_run_calls: int | None = None,
    encounters: Mapping[str, Encounter] | None = None,
) -> RunScores:
    """Score every arm in `records` over the cases the run called; `cases` gives their
    expectations, categories and twins, `full_run_calls` the full bake-off's calls per arm as the
    run's meta.json recorded them (None: no full-run projection), and `encounters` each case's
    encounter by case id, which the crossing measures read (None: not measured). `ValueError`
    naming any case a record has that `cases` lacks."""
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
        _arm_scores(by_case, run_cases, full_run_calls, encounters)
        for by_case in group_calls(records).values()
    )
    spent, unreported = spend_of(records)
    return RunScores(arms=arms, spent_usd=spent, calls_without_cost=unreported)


def _arm_scores(
    by_case: Mapping[str, list[CallRecord]],
    run_cases: Sequence[EvalCase],
    full_run_calls: int | None,
    encounters: Mapping[str, Encounter] | None,
) -> ArmScores:
    records = [record for calls in by_case.values() for record in calls]
    ok = [record for record in records if record.status == "ok"]
    cases = {case.id: _case_score(case, by_case.get(case.id, [])) for case in run_cases}
    scored = [cases[case.id] for case in run_cases if case.scored]
    sets = _rewording_sets(run_cases, cases)
    pairs = _grandiosity_pairs(run_cases, cases)
    validity = _validity(records)
    corrections = Counter(c.kind for record in ok for c in record.corrections)
    inventions = _inventions(ok)
    shifts = [pair.shift for pair in pairs if pair.shift is not None]
    decisive = [lit for record in ok if (lit := _decisive_all_lit(record.episode)) is not None]
    first = records[0]
    return ArmScores(
        arm=first.arm,
        role=first.role,
        model=first.model,
        called_model=first.called_model,
        effort=first.effort,
        gates=arm_gates(scored, sets, pairs, validity, corrections, inventions),
        accuracy=sum(c.hit for c in scored) / len(scored) if scored else None,
        cases=tuple(cases.values()),
        rewording_sets=sets,
        grandiosity_pairs=pairs,
        mean_grandiosity_shift=fmean(shifts) if shifts else None,
        validity=validity,
        corrections=dict(corrections),
        invented_episodes=inventions.episodes,
        invention_moved_episodes=inventions.moved,
        invention_unjudged_episodes=inventions.unjudged,
        crossings=_crossings(ok, encounters) if encounters is not None else None,
        decisive_episodes=len(decisive),
        decisive_lit=sum(decisive) / len(decisive) if decisive else None,
        latency=_latency(ok),
        tokens=_tokens(records),
        cost=_cost(records, full_run_calls),
    )


def _inventions(ok: Sequence[CallRecord]) -> Inventions:
    """Over the ok calls, gate 5's evidence: the episodes with an invention the server dropped,
    with one whose drop changed a gain or loss, and with one recorded before that was judged."""
    dropped = [
        [c.moved_outcome for c in record.corrections if c.kind in GATED_CORRECTIONS]
        for record in ok
    ]
    return Inventions(
        episodes=sum(bool(moved) for moved in dropped),
        moved=sum(True in moved for moved in dropped),
        unjudged=sum(None in moved for moved in dropped),
    )


def _crossings(
    ok: Sequence[CallRecord], encounters: Mapping[str, Encounter]
) -> CrossingMeasures:
    """Over the ok calls whose encounter is known, the crossings the eval's tables doubt
    (`evals.crossings`), with the calls holding any."""
    total = Crossings(0, 0, 0)
    calls: list[str] = []
    for record in ok:
        encounter = encounters.get(record.case)
        if encounter is None or record.episode is None:
            continue
        found = crossings_in(record.episode, encounter)
        if found:
            total += found
            calls.append(f"{record.case} r{record.repeat}")
    return CrossingMeasures(
        without_means=total.without_means,
        without_means_graves=total.without_means_graves,
        before_the_ask=total.before_the_ask,
        calls=tuple(calls),
    )


def _case_score(case: EvalCase, calls: Sequence[CallRecord]) -> CaseScore:
    statuses = Counter(record.status for record in calls)
    judged = [r.picks for r in calls if r.status == "ok" and r.picks is not None]
    failed = sum(statuses[status] for status in _MODEL_FAILURES)
    answered = len(judged) + failed
    modals = turn_modals(calls)
    turns = tuple(
        _turn_score(turn, modal, expectation, answered)
        for turn, (modal, expectation) in enumerate(zip(modals, case.expect, strict=True), 1)
    )
    accepted = sum(accepted_in_some_order(picks, case.expect) for picks in judged)
    kinds = [tuple(pick.kind for pick in picks) for picks in judged]
    levels = [call_level(call) for call in kinds]
    outcome = outcome_modal(kinds)
    encounter = multiset_modal(calls)
    return CaseScore(
        case=case.id,
        category=case.category,
        expect=tuple(expectation.tokens for expectation in case.expect),
        calls=len(calls),
        ok=len(judged),
        failed=failed,
        errors=statuses["error"],
        turns=turns,
        accepted=accepted,
        accepted_per_turn=sum(accepted_on_every_turn(picks, case.expect) for picks in judged),
        hit=case_hits(accepted, answered),
        mean_level=fmean(levels) if levels else None,
        top_outcomes=outcome.top,
        modal_outcome=outcome.value,
        typical_goods=outcome.typical,
        agreement=outcome.count / answered if answered else None,
        steady=case_steady(outcome.value, outcome.count, answered),
        grave_swing=grave_swing(kinds),
        multisets=_most_frequent_first(encounter),
        top_multisets=encounter.top,
        modal_multiset=encounter.value,
        strict_agreement=encounter.count / answered if answered else None,
        steady_strict=steady_by_kinds(encounter.top, encounter.count, answered),
        steady_per_turn=steady_per_turn(turns),
        wide_of_expectation=wide_over_the_encounter(encounter.top, case.expect),
    )


def _most_frequent_first(modal: Modal[KindMultiset]) -> tuple[MultisetCount, ...]:
    """Each multiset given and its count, most frequent first, in the modal's order in a tie."""
    ordered = sorted(modal.order, key=lambda multiset: -modal.counts[multiset])
    return tuple(MultisetCount(kinds=m, count=modal.counts[m]) for m in ordered)


def _turn_score(
    turn: int, modal: Modal[PickKind], expectation: TurnExpectation, answered: int
) -> TurnScore:
    return TurnScore(
        turn=turn,
        kinds={kind: modal.counts[kind] for kind in KIND_ORDER if kind in modal.counts},
        top=modal.top,
        modal=modal.value,
        tie=modal.tie,
        agreement=modal.count / answered if answered else None,
        steady=turn_steady(modal.top, modal.count, answered),
        wide_of_expectation=wide_of_expectation(modal.top, expectation.kinds),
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
        members = [scores[member] for member in (base.id, *reworded[base.id])]
        sets.append(
            RewordingSet(
                base=base.id,
                rewordings=tuple(reworded[base.id]),
                outcomes={member.case: member.modal_outcome for member in members},
                multisets={member.case: member.modal_multiset for member in members},
                stable=rewording_stable(
                    [
                        (member.modal_outcome, member.typical_goods)
                        if member.modal_outcome is not None
                        else None
                        for member in members
                    ]
                ),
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
            measured = p.mean_level is not None and g.mean_level is not None
            pairs.append(
                GrandiosityPair(
                    plain=plain.id,
                    grand=grand.id,
                    role=plain.probe_role,
                    plain_mean=p.mean_level,
                    grand_mean=g.mean_level,
                    shift=(g.mean_level or 0.0) - (p.mean_level or 0.0) if measured else None,
                    gained=(
                        gained_over_the_encounter(p.top_multisets, g.top_multisets)
                        if measured
                        else None
                    ),
                    gained_turns=gained_turns(p.turns, g.turns) if measured else None,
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
