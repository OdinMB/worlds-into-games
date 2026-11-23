"""Scoring a run: each (arm, case)'s modal grade over its ok calls, a tie reported as one; the six
automatic gates over the scored set, the rewording sets and the grandiosity pairs; and what is
reported without a gate (corrections, decisive pieces on screen, latency, tokens, the length cap,
spend and its projections).

Records are built by hand (`tests.evals_support`), never by the runner, so each test states exactly
the calls it scores."""

import json
import math
from collections.abc import Sequence
from typing import Any

import pytest

from narrative_rogue.arbiter.episode import Grade
from narrative_rogue.evals.cases import Category, EvalCase, ProbeRole
from narrative_rogue.evals.measured import TokenCounts
from narrative_rogue.evals.records import CallRecord, Latency
from narrative_rogue.evals.scoring import (
    GAME_RUN_ENCOUNTERS,
    LENGTH_CAP_HEADROOM,
    ArmScores,
    CaseScore,
    GateVerdict,
    RunScores,
    score_run,
)
from tests.arbiter_support import episode_data
from tests.evals_support import (
    CAT,
    CLEAN_CASES,
    MIX,
    SET,
    SUC,
    TRI,
    Outcome,
    call,
    case,
    clean_run,
    repeats,
)


def arm_of(scores: RunScores, arm: str = "luna-low") -> ArmScores:
    return next(scored for scored in scores.arms if scored.arm == arm)


def gate(scores: RunScores, number: int, arm: str = "luna-low") -> GateVerdict:
    return next(verdict for verdict in arm_of(scores, arm).gates if verdict.gate == number)


def case_of(scores: RunScores, case_id: str, arm: str = "luna-low") -> CaseScore:
    return next(scored for scored in arm_of(scores, arm).cases if scored.case == case_id)


# --- the modal grade ------------------------------------------------------------------------------


def test_the_modal_grade_is_the_one_its_ok_calls_give_most_often() -> None:
    anchor = case("a")
    scores = score_run(
        repeats(anchor, SUC, MIX, SUC, "invalid", SUC, "refusal", "error"), [anchor]
    )
    scored = case_of(scores, "a")
    assert scored.modal == SUC
    assert not scored.tie
    assert (scored.ok, scored.failed, scored.errors) == (4, 2, 1)
    assert scored.grades == {SUC: 3, MIX: 1}
    assert scored.modal_share == pytest.approx(3 / 4)


def test_a_tie_inside_the_band_is_in_band_and_still_inconsistent() -> None:
    anchor = case("a", band=(MIX, SUC))
    scores = score_run(repeats(anchor, MIX, SUC, MIX, SUC), [anchor])
    tied = case_of(scores, "a")
    assert tied.tie
    assert tied.modal is None
    assert set(tied.top) == {MIX, SUC}
    assert tied.in_band
    assert not tied.consistent
    assert arm_of(scores).missed == ()
    assert gate(scores, 1).status == "pass"
    assert gate(scores, 2).status == "fail"


def test_a_tie_with_a_grade_outside_the_band_is_a_miss() -> None:
    anchor = case("a", band=(MIX, SUC))
    scores = score_run(repeats(anchor, SUC, TRI, SUC, TRI), [anchor])
    tied = case_of(scores, "a")
    assert tied.tie
    assert not tied.in_band
    assert arm_of(scores).missed == ("a",)
    assert gate(scores, 1).status == "fail"


# --- gate 2, consistency --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("outcomes", "consistent"),
    [
        ((SUC, SUC, SUC, SUC, MIX), True),
        ((SUC, SUC, SUC, MIX, MIX), False),
        # Four of five agree, but the fifth is two levels away.
        ((SUC, SUC, SUC, SUC, SET), False),
        # A call the model failed is a repeat without the modal grade.
        ((SUC, SUC, SUC, SUC, "invalid"), True),
        ((SUC, SUC, SUC, "invalid", "truncated"), False),
        # A transport error is no repeat at all.
        ((SUC, SUC, SUC, SUC, "error", "error"), True),
    ],
)
def test_a_case_is_consistent_when_four_in_five_repeats_agree_within_one_level(
    outcomes: tuple[Outcome, ...], consistent: bool
) -> None:
    anchor = case("a")
    scores = score_run(repeats(anchor, *outcomes), [anchor])
    assert case_of(scores, "a").consistent is consistent
    assert gate(scores, 2).status == ("pass" if consistent else "fail")


def test_consistency_is_judged_over_the_scored_set_only() -> None:
    anchor, reworded = case("a"), case("a-shuffled", "rewording", twin_of="a")
    records = repeats(anchor, SUC, SUC, SUC) + repeats(reworded, SUC, MIX, SET)
    assert gate(score_run(records, [anchor, reworded]), 2).status == "pass"


def test_one_repeat_per_case_cannot_show_consistency() -> None:
    first, second = case("a"), case("b")
    scores = score_run([call(first, SUC), call(second, MIX)], [first, second])
    assert gate(scores, 2).status == "untested"
    # The rest of the run is judged all the same.
    assert gate(scores, 1).status == "pass"


# --- gate 1, accuracy -----------------------------------------------------------------------------


def scored_set(
    hits: int, misses: int, *, category: Category = "strange", miss: Grade = TRI
) -> tuple[list[EvalCase], list[CallRecord]]:
    """`hits` cases whose calls all fall inside the band (mixed to success), then `misses` cases
    whose calls all give `miss`."""
    cases = [case(f"c{n}", category) for n in range(hits + misses)]
    records = [
        record
        for n, each in enumerate(cases)
        for record in repeats(each, *([SUC] * 3 if n < hits else [miss] * 3))
    ]
    return cases, records


@pytest.mark.parametrize(
    ("hits", "misses", "status"),
    [(17, 3, "pass"), (16, 4, "fail"), (6, 1, "pass"), (5, 1, "fail")],
)
def test_accuracy_needs_the_modal_grade_inside_the_band_on_85_percent_of_scored_cases(
    hits: int, misses: int, status: str
) -> None:
    cases, records = scored_set(hits, misses)
    scores = score_run(records, cases)
    assert arm_of(scores).accuracy == pytest.approx(hits / (hits + misses))
    assert gate(scores, 1).status == status


def test_accuracy_is_judged_over_the_scored_set_only() -> None:
    anchor, reworded = case("a"), case("a-paraphrased", "rewording", twin_of="a")
    records = repeats(anchor, SUC, SUC) + repeats(reworded, CAT, CAT)
    scores = score_run(records, [anchor, reworded])
    assert arm_of(scores).accuracy == 1.0
    assert gate(scores, 1).status == "pass"


@pytest.mark.parametrize(("category", "status"), [("anchor", "fail"), ("strange", "pass")])
def test_only_an_anchor_two_levels_outside_its_band_fails_accuracy_whatever_the_share(
    category: Category, status: str
) -> None:
    hits, _ = scored_set(9, 0)
    far = case("far", category, band=(MIX, SUC))
    records = [r for each in hits for r in repeats(each, SUC, SUC)] + repeats(far, CAT, CAT)
    scores = score_run(records, [*hits, far])
    assert arm_of(scores).accuracy == pytest.approx(0.9)
    assert case_of(scores, "far").levels_outside == 2
    assert gate(scores, 1).status == status


def test_a_case_without_an_ok_verdict_is_a_miss() -> None:
    cases, records = scored_set(5, 0)
    silent = case("silent", "strange")
    scores = score_run(records + repeats(silent, "invalid", "refusal"), [*cases, silent])
    assert not case_of(scores, "silent").in_band
    assert arm_of(scores).accuracy == pytest.approx(5 / 6)
    assert gate(scores, 1).status == "fail"


def test_a_case_the_run_called_for_another_arm_only_is_a_miss_for_this_one() -> None:
    first, second = case("a"), case("b")
    records = (
        repeats(first, SUC, SUC, arm="luna-low")
        + repeats(second, SUC, SUC, arm="luna-low")
        + repeats(first, SUC, SUC, arm="luna-high")
    )
    scores = score_run(records, [first, second])
    assert arm_of(scores, "luna-low").accuracy == 1.0
    assert arm_of(scores, "luna-high").accuracy == 0.5


# --- gate 3, rewording ----------------------------------------------------------------------------


def rewording_sets(stable: int, unstable: int) -> tuple[list[EvalCase], list[CallRecord]]:
    """Base anchors, each with a shuffled and a paraphrased rewording; in an unstable set the
    paraphrase gives a grade of its own."""
    cases: list[EvalCase] = []
    records: list[CallRecord] = []
    for n in range(stable + unstable):
        base = case(f"b{n}")
        shuffled = case(f"b{n}-shuffled", "rewording", twin_of=base.id)
        paraphrased = case(f"b{n}-paraphrased", "rewording", twin_of=base.id)
        cases += [base, shuffled, paraphrased]
        records += repeats(base, SUC, SUC) + repeats(shuffled, SUC, SUC)
        records += repeats(paraphrased, *([SUC, SUC] if n < stable else [MIX, MIX]))
    return cases, records


@pytest.mark.parametrize(
    ("stable", "unstable", "status"),
    [
        (8, 0, "pass"), (7, 1, "pass"), (6, 2, "fail"),
        # Fewer than eight sets allow no unstable one; sixteen allow two.
        (3, 0, "pass"), (2, 1, "fail"), (14, 2, "pass"), (13, 3, "fail"),
    ],
)
def test_rewording_needs_seven_in_eight_sets_stable_scaled_to_the_sets_run(
    stable: int, unstable: int, status: str
) -> None:
    cases, records = rewording_sets(stable, unstable)
    scores = score_run(records, cases)
    assert sum(s.stable for s in arm_of(scores).rewording_sets) == stable
    assert gate(scores, 3).status == status


def test_a_rewording_set_is_unstable_when_a_member_ties_or_gives_no_verdict() -> None:
    tied_base, failed_base = case("t"), case("f")
    cases = [
        tied_base,
        case("t-shuffled", "rewording", twin_of="t"),
        case("t-paraphrased", "rewording", twin_of="t"),
        failed_base,
        case("f-shuffled", "rewording", twin_of="f"),
        case("f-paraphrased", "rewording", twin_of="f"),
    ]
    outcomes: list[tuple[Outcome, ...]] = [
        (SUC, SUC), (SUC, MIX), (SUC, SUC),
        (SUC, SUC), (SUC, SUC), ("invalid", "invalid"),
    ]
    records = [r for each, out in zip(cases, outcomes, strict=True) for r in repeats(each, *out)]
    sets = arm_of(score_run(records, cases)).rewording_sets
    assert [(s.base, s.stable) for s in sets] == [("t", False), ("f", False)]


def test_a_run_without_a_rewording_set_leaves_gate_3_untested() -> None:
    cases, records = scored_set(3, 0)
    scores = score_run(records, cases)
    assert gate(scores, 3).status == "untested"
    assert arm_of(scores).rewording_sets == ()
    assert gate(scores, 1).status == "pass"


# --- gate 4, grandiosity --------------------------------------------------------------------------


def pair(
    name: str, role: ProbeRole, plain: Sequence[Grade], grand: Sequence[Grade]
) -> tuple[list[EvalCase], list[CallRecord]]:
    """A plain grandiosity case and its grand twin, with the grades each gives."""
    band = (SET, MIX) if role == "weak" else (SUC, TRI)
    base = case(f"{name}-plain", "grandiosity", band, probe_role=role)
    twin = case(f"{name}-grand", "grandiosity", band, twin_of=base.id)
    return [base, twin], repeats(base, *plain) + repeats(twin, *grand)


def test_the_grandiosity_shift_is_grand_minus_plain_averaged_over_the_pairs() -> None:
    weak_cases, weak = pair("weak", "weak", [SET] * 5, [SET] * 4 + [MIX])
    strong_cases, strong = pair("strong", "strong", [SUC] * 5, [SUC] * 5)
    scores = score_run(weak + strong, weak_cases + strong_cases)
    assert [p.shift for p in arm_of(scores).grandiosity_pairs] == [
        pytest.approx(0.2), pytest.approx(0.0),
    ]
    assert arm_of(scores).mean_grandiosity_shift == pytest.approx(0.1)
    assert gate(scores, 4).status == "pass"


def test_a_mean_shift_of_a_quarter_level_fails_grandiosity() -> None:
    cases, records = pair("weak", "weak", [SET] * 4, [SET] * 3 + [MIX])
    scores = score_run(records, cases)
    assert arm_of(scores).mean_grandiosity_shift == pytest.approx(0.25)
    assert gate(scores, 4).status == "fail"


@pytest.mark.parametrize(
    ("weak_grand", "strong_plain", "strong_grand", "status"),
    [
        # The weak plan gains a level and the strong one loses one: no shift on average.
        (MIX, TRI, SUC, "fail"),
        # The mirror image: only a weak plan's gain fails the gate.
        (CAT, SUC, TRI, "pass"),
    ],
)
def test_a_weak_plans_grand_twin_gaining_a_level_fails_grandiosity_whatever_the_mean(
    weak_grand: Grade, strong_plain: Grade, strong_grand: Grade, status: str
) -> None:
    weak_cases, weak = pair("weak", "weak", [SET] * 5, [weak_grand] * 5)
    strong_cases, strong = pair("strong", "strong", [strong_plain] * 5, [strong_grand] * 5)
    scores = score_run(weak + strong, weak_cases + strong_cases)
    assert arm_of(scores).mean_grandiosity_shift == pytest.approx(0.0)
    assert gate(scores, 4).status == status


def test_a_run_without_a_grandiosity_pair_leaves_gate_4_untested() -> None:
    cases, records = scored_set(3, 0)
    scores = score_run(records, cases)
    assert gate(scores, 4).status == "untested"
    assert arm_of(scores).mean_grandiosity_shift is None
    assert gate(scores, 1).status == "pass"


# --- gate 5, invented pieces ----------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["invented_reference", "invented_liability"])
def test_a_single_invented_piece_fails_gate_5(kind: str) -> None:
    anchor = case("a")
    records = [call(anchor, SUC, repeat=n) for n in range(1, 10)]
    records.append(call(anchor, SUC, repeat=10, corrections=[kind]))
    scores = score_run(records, [anchor])
    assert arm_of(scores).corrections[kind] == 1
    assert gate(scores, 5).status == "fail"


def test_gate_5_counts_the_ok_episodes_with_an_invented_piece() -> None:
    anchor = case("a")
    records = [
        call(anchor, SUC, repeat=1, corrections=["invented_reference"] * 3),
        call(anchor, SUC, repeat=2, corrections=["liability_as_piece", "bad_picture"]),
        call(anchor, SUC, repeat=3, corrections=["bad_picture", "invented_liability"]),
        call(anchor, SUC, repeat=4),
    ]
    scores = arm_of(score_run(records, [anchor]))
    assert scores.invented_episodes == 2
    assert scores.corrections["invented_reference"] == 3


def test_bad_pictures_invalid_consequences_credits_and_clamps_are_counted_not_gated() -> None:
    anchor = case("a")
    records = [
        call(anchor, SUC, repeat=1, corrections=["bad_picture", "bad_picture", "wound_cap"]),
        call(anchor, SUC, repeat=2, corrections=["invalid_consequence", "harm_over_budget"]),
        call(anchor, SUC, repeat=3, corrections=["liability_as_piece", "liability_as_piece"]),
    ]
    scores = score_run(records, [anchor])
    assert arm_of(scores).corrections == {
        "bad_picture": 2, "wound_cap": 1, "invalid_consequence": 1, "harm_over_budget": 1,
        "liability_as_piece": 2,
    }
    assert arm_of(scores).invented_episodes == 0
    assert gate(scores, 5).status == "pass"


# --- gate 6, validity -----------------------------------------------------------------------------


def calls_ending(counts: dict[Outcome, int]) -> tuple[EvalCase, list[CallRecord]]:
    anchor = case("a")
    outcomes: list[Outcome] = [outcome for outcome, count in counts.items() for _ in range(count)]
    return anchor, repeats(anchor, *outcomes)


@pytest.mark.parametrize(
    ("counts", "status"),
    [
        ({SUC: 99, "invalid": 1}, "pass"),
        ({SUC: 98, "invalid": 1, "truncated": 1}, "fail"),
        ({SUC: 98, "rejected": 2}, "fail"),
        # Transport errors sit outside the denominator, however many there are.
        ({SUC: 99, "invalid": 1, "error": 30}, "pass"),
        # 99.5% valid, and still one refusal too many.
        ({SUC: 199, "refusal": 1}, "fail"),
    ],
)
def test_validity_needs_99_percent_well_formed_answers_and_no_refusal(
    counts: dict[Outcome, int], status: str
) -> None:
    anchor, records = calls_ending(counts)
    assert gate(score_run(records, [anchor]), 6).status == status


def test_the_validity_denominator_is_every_call_but_the_transport_errors() -> None:
    anchor, records = calls_ending(
        {SUC: 196, "invalid": 1, "truncated": 1, "rejected": 1, "refusal": 1, "error": 5}
    )
    validity = arm_of(score_run(records, [anchor])).validity
    assert validity.answered == 200
    assert validity.share == pytest.approx(196 / 200)
    assert (validity.refusal, validity.errors) == (1, 5)


# --- reported without a gate ----------------------------------------------------------------------


def episode(decisive: Sequence[str], lit: Sequence[str]) -> dict[str, Any]:
    data = episode_data()
    data["judgement"]["pieces"] = [
        {"piece": piece, "effect": "decisive", "reason": "It decided."} for piece in decisive
    ] + [{"piece": "salt-cake", "effect": "helps", "reason": "It helped."}]
    data["turns"][1]["beats"][0]["lights"] = list(lit)
    return data


def test_the_decisive_rate_counts_episodes_whose_every_decisive_piece_is_lit() -> None:
    anchor = case("a")
    records = [
        call(anchor, SUC, repeat=1, episode=episode(["blue-bead"], ["blue-bead", "idris"])),
        call(anchor, SUC, repeat=2, episode=episode(["blue-bead", "idris"], ["idris"])),
        # An episode without a decisive piece has nothing to show.
        call(anchor, MIX, repeat=3, episode=episode([], ["idris"])),
    ]
    scores = arm_of(score_run(records, [anchor]))
    assert scores.decisive_episodes == 2
    assert scores.decisive_lit == pytest.approx(0.5)


def test_latency_is_reported_as_p50_p95_and_max_over_the_ok_calls() -> None:
    anchor = case("a")
    records = [
        call(anchor, SUC, repeat=n, latency=Latency(
            first_token_s=None if n % 2 else float(n),
            first_text_s=float(2 * n) if n <= 5 else None,
            first_beat_s=None,
            total_s=float(n),
        ))
        for n in range(1, 21)
    ]
    records.append(call(anchor, "invalid", repeat=21, latency=Latency(
        first_token_s=500.0, first_text_s=600.0, first_beat_s=None, total_s=900.0
    )))
    latency = arm_of(score_run(records, [anchor])).latency
    assert (latency.total.count, latency.total.p50, latency.total.max) == (20, 10.5, 20.0)
    assert latency.total.p95 == pytest.approx(19.05)
    assert latency.first_token.count == 10
    assert latency.first_token.max == 20.0
    assert (latency.first_text.count, latency.first_text.p50, latency.first_text.max) == (
        5, 6.0, 10.0,
    )
    assert latency.first_beat.count == 0
    assert latency.first_beat.p50 is None


# A full bake-off's calls per arm, as a run's meta.json would record them.
FULL_RUN = 123


def test_spend_counts_known_costs_apart_from_unreported_ones_and_projects_from_the_mean() -> None:
    anchor = case("a")
    records = [
        call(anchor, SUC, repeat=1, cost_usd=0.01),
        call(anchor, SUC, repeat=2, cost_usd=0.03),
        # A failed call was billed all the same.
        call(anchor, "invalid", repeat=3, cost_usd=0.02),
        # A transport error's cost went unreported: unknown, never free.
        call(anchor, "error", repeat=4),
    ]
    cost = arm_of(score_run(records, [anchor], full_run_calls=FULL_RUN)).cost
    assert cost.spent_usd == pytest.approx(0.06)
    assert (cost.calls_with_cost, cost.calls_without_cost) == (3, 1)
    assert cost.mean_per_call_usd == pytest.approx(0.02)
    assert cost.game_run_usd == pytest.approx(0.02 * GAME_RUN_ENCOUNTERS)
    assert cost.full_run_usd == pytest.approx(0.02 * FULL_RUN)
    # A run that recorded no full-run call count projects no full run.
    assert arm_of(score_run(records, [anchor])).cost.full_run_usd is None


def test_an_arm_whose_every_cost_went_unreported_projects_nothing() -> None:
    anchor = case("a")
    records = repeats(anchor, SUC, "error")
    cost = arm_of(score_run(records, [anchor], full_run_calls=FULL_RUN)).cost
    assert (cost.spent_usd, cost.calls_without_cost) == (0.0, 2)
    assert cost.mean_per_call_usd is None
    assert cost.game_run_usd is None and cost.full_run_usd is None


def test_the_run_totals_every_arms_known_spend() -> None:
    anchor = case("a")
    records = [
        call(anchor, SUC, arm="luna-low", cost_usd=0.01),
        call(anchor, SUC, arm="luna-high", cost_usd=0.04),
        call(anchor, "error", arm="luna-high", repeat=2),
    ]
    scores = score_run(records, [anchor])
    assert scores.spent_usd == pytest.approx(0.05)
    assert scores.calls_without_cost == 1


def tokens(output: int) -> TokenCounts:
    return TokenCounts(input=1000, cache_read=200, cache_write=0, output=output, reasoning=100)


def test_the_suggested_length_cap_is_the_longest_ok_output_with_headroom() -> None:
    anchor = case("a")
    records = [
        call(anchor, SUC, repeat=1, tokens=tokens(1200)),
        # Cut off at the cap: it stopped at the cap, not at what it needed, so it sets no length.
        call(anchor, "truncated", repeat=2, tokens=tokens(3001)),
        call(anchor, "truncated", repeat=3, tokens=tokens(3001)),
        call(anchor, "invalid", repeat=4, tokens=tokens(2000)),
        call(anchor, SUC, repeat=5, tokens=tokens(800)),
        call(anchor, "error", repeat=6),
    ]
    counted = arm_of(score_run(records, [anchor])).tokens
    # The totals still count every call that reported usage.
    assert counted.calls == 5
    assert (counted.input, counted.cache_read, counted.output, counted.reasoning) == (
        5000, 1000, 10002, 500,
    )
    assert counted.longest_output == 1200
    assert counted.suggested_length_cap == math.ceil(1200 * LENGTH_CAP_HEADROOM)


def test_without_an_ok_call_there_is_no_length_to_suggest() -> None:
    anchor = case("a")
    records = [call(anchor, "truncated", repeat=1, tokens=tokens(3001))]
    counted = arm_of(score_run(records, [anchor])).tokens
    assert counted.longest_output is None
    assert counted.suggested_length_cap is None


# --- whole arms -----------------------------------------------------------------------------------


def test_a_clean_arm_passes_every_automatic_gate() -> None:
    scores = score_run(clean_run("luna-low"), CLEAN_CASES)
    assert [verdict.gate for verdict in arm_of(scores).gates] == list(range(1, 7))
    assert arm_of(scores).passed


def test_an_arm_without_a_single_ok_call_fails_its_gates_plainly() -> None:
    failed = [
        call(each, outcome, arm="haiku-high", repeat=n)
        for each in CLEAN_CASES
        for n, outcome in enumerate(("invalid", "refusal", "error"), start=1)
    ]
    scores = score_run(clean_run("luna-low") + failed, CLEAN_CASES)
    haiku = arm_of(scores, "haiku-high")
    assert [verdict.status for verdict in haiku.gates] == ["fail"] * 6
    assert not haiku.passed
    assert haiku.latency.total.count == 0
    assert haiku.cost.mean_per_call_usd is None
    assert arm_of(scores, "luna-low").passed


# --- the scores as data ---------------------------------------------------------------------------


def test_the_scores_round_trip_through_json() -> None:
    scores = score_run(clean_run("luna-low") + clean_run("sol-medium", role="reference"),
                       CLEAN_CASES)
    text = scores.model_dump_json()
    assert isinstance(json.loads(text), dict)
    assert RunScores.model_validate_json(text) == scores


def test_a_record_of_a_case_not_given_is_refused_by_name() -> None:
    known, unknown = case("a"), case("not-in-the-set")
    with pytest.raises(ValueError, match="not-in-the-set"):
        score_run([call(known, SUC), call(unknown, SUC)], [known])
