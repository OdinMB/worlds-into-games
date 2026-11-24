"""Scoring a run: each (arm, case)'s outcome over the encounter under the owner's one-gain slack,
its kinds over the encounter in any order and its turns, each judged by what its ok calls end with
most often, a tie reported as one; the calls accepted in some order of the turns, and on every
turn as they fell; the six automatic gates over the scored set, the rewording sets and the
grandiosity pairs; and what is reported without a gate (corrections, decisive pieces on screen,
latency, tokens, the length cap, spend and its projections).

Records are built by hand (`tests.evals_support`), never by the runner, so each test states exactly
the calls it scores."""

import json
import math
from collections.abc import Sequence
from fractions import Fraction
from typing import Any

import pytest

from narrative_rogue.evals import gates, outcomes
from narrative_rogue.evals.cases import EvalCase, Expectation, ProbeRole
from narrative_rogue.evals.measured import TokenCounts
from narrative_rogue.evals.picks import PickKind
from narrative_rogue.evals.records import CallRecord, CallStatus, Latency
from narrative_rogue.evals.scores import (
    ArmScores,
    CaseScore,
    CrossingMeasures,
    GateVerdict,
    RunScores,
)
from narrative_rogue.evals.scoring import GAME_RUN_ENCOUNTERS, LENGTH_CAP_HEADROOM, score_run
from tests.arbiter_support import episode_data, judged, liability
from tests.evals_support import (
    BAD,
    CLEAN_CASES,
    GOOD,
    GRAVE,
    NONE,
    Kinds,
    Outcome,
    call,
    case,
    clean_run,
    every,
    expecting,
    has_line,
    repeats,
    well_encounter,
)


def arm_of(scores: RunScores, arm: str = "luna-low") -> ArmScores:
    return next(scored for scored in scores.arms if scored.arm == arm)


def gate(scores: RunScores, number: int, arm: str = "luna-low") -> GateVerdict:
    return next(verdict for verdict in arm_of(scores, arm).gates if verdict.gate == number)


def case_of(scores: RunScores, case_id: str, arm: str = "luna-low") -> CaseScore:
    return next(scored for scored in arm_of(scores, arm).cases if scored.case == case_id)


def turn_two(kind: PickKind | CallStatus) -> Outcome:
    """An ok call good on turns 1 and 3 and `kind` on turn 2; a failure as it is."""
    return (GOOD, kind, GOOD) if isinstance(kind, PickKind) else kind


# --- each turn's modal kind -----------------------------------------------------------------------


def test_each_turns_modal_kind_is_over_the_ok_calls_and_its_agreement_over_the_answered() -> None:
    anchor = case("a")
    scores = score_run(
        repeats(anchor, (GOOD, NONE, BAD), (GOOD, GOOD, BAD), (GOOD, NONE, BAD), "invalid",
                (GOOD, NONE, BAD), "refusal", "error"),
        [anchor],
    )
    scored = case_of(scores, "a")
    assert (scored.ok, scored.failed, scored.errors) == (4, 2, 1)
    second = scored.turns[1]
    assert second.kinds == {NONE: 3, GOOD: 1}
    assert (second.modal, second.tie) == (NONE, False)
    assert second.agreement == pytest.approx(3 / 6)
    # Over the encounter, order ignored: bad, none and good in three calls, worst first.
    assert scored.modal_multiset == (BAD, NONE, GOOD)
    assert [(m.kinds, m.count) for m in scored.multisets] == [
        ((BAD, NONE, GOOD), 3), ((BAD, GOOD, GOOD), 1),
    ]
    assert scored.strict_agreement == pytest.approx(3 / 6)
    # The same bad, and one good or two: one outcome under the owner's slack.
    assert scored.modal_outcome == outcomes.Outcome(losses=(BAD,), goods=(1, 2))
    assert scored.typical_goods == (1,)
    assert scored.agreement == pytest.approx(4 / 6)


def test_a_tie_leaves_a_turn_without_a_modal_kind_and_a_case_without_a_modal_multiset() -> None:
    anchor = case("a")
    scored = case_of(score_run(repeats(anchor, every(GOOD), (GOOD, NONE, GOOD)), [anchor]), "a")
    tied = scored.turns[1]
    assert (tied.top, tied.modal, tied.tie) == ((NONE, GOOD), None, True)
    assert scored.top_multisets == ((NONE, GOOD, GOOD), every(GOOD))
    assert scored.modal_multiset is None
    # Their gains differ by one good, so the two calls end the same way.
    assert scored.modal_outcome == outcomes.Outcome(losses=(), goods=(2, 3))
    assert scored.typical_goods == (2, 3)


# --- gate 1, accuracy -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("outcomes", "accepted", "hit"),
    [
        ((every(GOOD),) * 3 + ((GOOD, GOOD, BAD),) * 2, 3, True),
        # Exactly half is not more than half.
        ((every(GOOD),) * 2 + ((GOOD, GOOD, BAD),) * 2, 2, False),
        # A call the model failed is answered, and not accepted.
        ((every(GOOD),) * 3 + ("invalid", "rejected", "refusal"), 3, False),
        # A transport error is no answer at all.
        ((every(GOOD),) * 3 + ("invalid", "invalid", "error", "error"), 3, True),
    ],
)
def test_a_case_hits_when_more_than_half_its_answered_calls_are_accepted_in_some_order(
    outcomes: tuple[Outcome, ...], accepted: int, hit: bool
) -> None:
    anchor = case("a")
    scored = case_of(score_run(repeats(anchor, *outcomes), [anchor]), "a")
    assert (scored.accepted, scored.hit) == (accepted, hit)


def test_a_call_is_accepted_when_its_picks_fit_the_expectation_in_some_order() -> None:
    # The owner's "Steady enough": the player sees the same gains and losses in any order. Turn
    # by turn, these calls put a good where turn 1 expects none; over the encounter they fit.
    quiet = case("quiet", "strange", expecting(["none"], ["good", "none"], ["good"]))
    outcomes = ((GOOD, NONE, GOOD), (GOOD, GOOD, NONE), every(GOOD))
    scored = case_of(score_run(repeats(quiet, *outcomes), [quiet]), "quiet")
    # Three goods cannot fit: turn 1 accepts only none.
    assert (scored.accepted, scored.accepted_per_turn, scored.hit) == (2, 0, True)


def scored_set(hits: int, misses: int) -> tuple[list[EvalCase], list[CallRecord]]:
    """`hits` strange cases whose calls are all accepted (good on every turn), then `misses` ones
    whose calls are all bad on every turn."""
    cases = [case(f"c{n}", "strange") for n in range(hits + misses)]
    records = [
        record
        for n, each in enumerate(cases)
        for record in repeats(each, *[every(GOOD) if n < hits else every(BAD)] * 3)
    ]
    return cases, records


@pytest.mark.parametrize(
    ("hits", "misses", "status"),
    [(17, 3, "pass"), (16, 4, "fail"), (6, 1, "pass"), (5, 1, "fail")],
)
def test_accuracy_needs_85_percent_of_the_scored_cases_to_hit(
    hits: int, misses: int, status: str
) -> None:
    cases, records = scored_set(hits, misses)
    scores = score_run(records, cases)
    assert arm_of(scores).accuracy == pytest.approx(hits / (hits + misses))
    assert len(arm_of(scores).missed) == misses
    assert gate(scores, 1).status == status


def test_accuracy_is_judged_over_the_scored_set_only() -> None:
    anchor, reworded = case("a"), case("a-paraphrased", "rewording", twin_of="a")
    records = repeats(anchor, every(GOOD), every(GOOD)) + repeats(reworded, *[every(GRAVE)] * 2)
    scores = score_run(records, [anchor, reworded])
    assert arm_of(scores).accuracy == 1.0
    assert arm_of(scores).missed == ()
    assert gate(scores, 1).status == "pass"


@pytest.mark.parametrize(
    ("second_turn", "outcomes", "wide"),
    [
        (["good"], [turn_two(GRAVE)] * 2, True),
        # Grave is wide of good, but not of bad, so not of every kind expected.
        (["good", "bad"], [turn_two(GRAVE)] * 2, False),
        # In a tie, any tied kind wide of every kind expected counts.
        (["good"], [turn_two(GRAVE), turn_two(NONE)], True),
        (["good"], [turn_two(BAD)] * 2, False),
    ],
)
def test_an_anchor_whose_modal_kind_is_wide_of_every_kind_expected_on_a_turn_fails_accuracy(
    second_turn: list[str], outcomes: list[Outcome], wide: bool
) -> None:
    hits, _ = scored_set(9, 0)
    far = case("far", expect=expecting(["good"], second_turn, ["good"]))
    records = [r for each in hits for r in repeats(each, every(GOOD))] + repeats(far, *outcomes)
    scores = score_run(records, [*hits, far])
    # The far case misses either way; nine hits in ten pass the share.
    assert arm_of(scores).missed == ("far",)
    assert case_of(scores, "far").wide_of_expectation is wide
    assert gate(scores, 1).status == ("fail" if wide else "pass")


def test_an_anchor_is_wide_only_when_no_order_of_its_modal_kinds_fits_its_expectation() -> None:
    hits, _ = scored_set(9, 0)
    late = case("late", expect=expecting(["grave"], ["good"], ["good"]))
    records = [r for each in hits for r in repeats(each, every(GOOD))]
    records += repeats(late, *[(GOOD, GRAVE, GOOD)] * 2)
    scores = score_run(records, [*hits, late])
    scored = case_of(scores, "late")
    # Turn by turn the grave sits where a good is expected and a good where the grave is,
    # reported only; over the encounter the grave fits turn 1.
    assert [turn.wide_of_expectation for turn in scored.turns] == [True, True, False]
    assert not scored.wide_of_expectation
    assert scored.hit
    assert gate(scores, 1).status == "pass"


def test_only_an_anchor_wide_of_its_expectation_fails_accuracy_whatever_the_share() -> None:
    hits, _ = scored_set(9, 0)
    far = case("far", "strange")
    records = [r for each in hits for r in repeats(each, every(GOOD))]
    records += repeats(far, *[every(GRAVE)] * 2)
    scores = score_run(records, [*hits, far])
    assert case_of(scores, "far").wide_of_expectation
    assert gate(scores, 1).status == "pass"


def test_a_case_without_an_ok_call_is_a_miss() -> None:
    cases, records = scored_set(5, 0)
    silent = case("silent", "strange")
    scores = score_run(records + repeats(silent, "invalid", "refusal"), [*cases, silent])
    assert not case_of(scores, "silent").hit
    assert arm_of(scores).accuracy == pytest.approx(5 / 6)
    assert gate(scores, 1).status == "fail"


def test_a_case_the_run_called_for_another_arm_only_is_a_miss_for_this_one() -> None:
    first, second = case("a"), case("b")
    records = (
        repeats(first, every(GOOD), every(GOOD), arm="luna-low")
        + repeats(second, every(GOOD), every(GOOD), arm="luna-low")
        + repeats(first, every(GOOD), every(GOOD), arm="luna-high")
    )
    scores = score_run(records, [first, second])
    assert arm_of(scores, "luna-low").accuracy == 1.0
    assert arm_of(scores, "luna-high").accuracy == 0.5
    assert arm_of(scores, "luna-high").missed == ("b",)


# --- gate 2, consistency --------------------------------------------------------------------------

# Bad, none and good, each call on its own turns: one kind multiset in four turn orders.
SAME_KINDS: tuple[Kinds, ...] = ((GOOD, NONE, BAD), (BAD, GOOD, NONE), (NONE, BAD, GOOD),
                                 (GOOD, NONE, BAD))


@pytest.mark.parametrize(
    ("calls", "steady"),
    [
        ((*SAME_KINDS, every(GOOD)), True),
        ((*SAME_KINDS[:3], every(GOOD), every(GOOD)), False),
        # A call the model failed is answered, without the modal outcome.
        ((*SAME_KINDS, "invalid"), True),
        ((*SAME_KINDS[:3], "invalid", "truncated"), False),
        # A transport error is no answer at all.
        ((*SAME_KINDS, "error", "error"), True),
    ],
)
def test_a_case_is_steady_when_one_outcome_holds_four_in_five_answered_calls(
    calls: tuple[Outcome, ...], steady: bool
) -> None:
    anchor = case("a")
    scores = score_run(repeats(anchor, *calls), [anchor])
    scored = case_of(scores, "a")
    assert scored.steady is steady
    assert gate(scores, 2).status == ("pass" if steady else "fail")


@pytest.mark.parametrize(
    ("calls", "steady", "strict"),
    [
        # The owner's slack: the same losses, gains one apart.
        ((every(GOOD), every(GOOD), turn_two(NONE), turn_two(NONE), every(GOOD)), True, False),
        (((BAD, GOOD, GOOD), (BAD, GOOD, NONE)) * 2 + ((BAD, GOOD, GOOD),), True, False),
        # Gains two apart.
        ((*[every(GOOD)] * 3, (GOOD, NONE, NONE), (NONE, NONE, GOOD)), False, False),
        # A loss in some repeats and not others, whatever the gains.
        ((*[every(NONE)] * 3, (BAD, NONE, NONE), (NONE, BAD, NONE)), False, False),
        # One set of kinds in every repeat is steady both ways.
        ((every(GOOD),) * 5, True, True),
    ],
)
def test_repeats_whose_losses_match_and_gains_differ_by_one_are_steady(
    calls: tuple[Outcome, ...], steady: bool, strict: bool
) -> None:
    anchor = case("a")
    scores = score_run(repeats(anchor, *calls), [anchor])
    scored = case_of(scores, "a")
    assert (scored.steady, scored.steady_strict) == (steady, strict)
    assert gate(scores, 2).status == ("pass" if steady else "fail")
    # The strict figure, one set of kinds alone, is reported beside the gate.
    assert has_line(
        gate(scores, 2).detail, words=["kinds alone", "not gating"], numbers=[int(strict), 1]
    )


def test_a_tied_modal_outcome_is_never_steady(monkeypatch: pytest.MonkeyPatch) -> None:
    # Half of the answered calls would do, so only the tie keeps the case unsteady.
    monkeypatch.setattr(gates, "CASE_AGREEMENT", Fraction(1, 2))
    anchor = case("a")
    tied = case_of(score_run(repeats(anchor, every(GOOD), turn_two(BAD)), [anchor]), "a")
    assert tied.modal_outcome is None and not tied.steady
    halves = repeats(anchor, every(GOOD), every(GOOD), turn_two(BAD), every(BAD))
    assert case_of(score_run(halves, [anchor]), "a").steady


def test_per_turn_steadiness_is_reported_beside_gate_2_and_does_not_gate() -> None:
    moving, still = case("moving"), case("still")
    records = repeats(moving, *SAME_KINDS, every(GOOD)) + repeats(still, *[every(GOOD)] * 5)
    scores = score_run(records, [moving, still])
    scored = case_of(scores, "moving")
    # No turn holds one kind in four of five calls, yet the encounter's kinds do.
    assert not any(turn.steady for turn in scored.turns)
    assert (scored.steady_per_turn, scored.steady) == (False, True)
    assert case_of(scores, "still").steady_per_turn
    assert gate(scores, 2).status == "pass"
    # Both cases are steady and both are needed; the one steady per turn is reported.
    assert has_line(gate(scores, 2).detail, numbers=[1, 2])


@pytest.mark.parametrize(
    ("second_turn", "steady"),
    [
        ((GOOD, GOOD, GOOD, GOOD, NONE), True),
        ((GOOD, GOOD, GOOD, NONE, NONE), False),
        # A call the model failed is answered, without the modal kind.
        ((GOOD, GOOD, GOOD, GOOD, "invalid"), True),
        ((GOOD, GOOD, GOOD, "invalid", "truncated"), False),
        # A transport error is no answer at all.
        ((GOOD, GOOD, GOOD, GOOD, "error", "error"), True),
    ],
)
def test_a_turn_is_steady_when_its_modal_kind_holds_four_in_five_answered_calls(
    second_turn: tuple[PickKind | CallStatus, ...], steady: bool
) -> None:
    anchor = case("a")
    scored = case_of(score_run(repeats(anchor, *map(turn_two, second_turn)), [anchor]), "a")
    assert scored.turns[1].steady is steady
    assert scored.steady_per_turn is steady


def test_a_tied_turn_is_never_steady(monkeypatch: pytest.MonkeyPatch) -> None:
    # Half of the answered calls would do, so only the tie keeps the turn unsteady.
    monkeypatch.setattr(gates, "TURN_AGREEMENT", Fraction(1, 2))
    anchor = case("a")
    scored = case_of(score_run(repeats(anchor, every(GOOD), turn_two(NONE)), [anchor]), "a")
    first, second, _ = scored.turns
    assert first.steady
    assert second.tie and not second.steady
    assert not scored.steady_per_turn


def steady_and_not(steady: int, unsteady: int) -> tuple[list[EvalCase], list[CallRecord]]:
    """`steady` cases whose five repeats agree on every turn, then `unsteady` ones split three to
    two between all good and a bad among the goods."""
    cases = [case(f"c{n}") for n in range(steady + unsteady)]
    split = [every(GOOD), every(GOOD), every(GOOD), (GOOD, BAD, GOOD), (BAD, GOOD, GOOD)]
    records = [
        record
        for n, each in enumerate(cases)
        for record in repeats(each, *([every(GOOD)] * 5 if n < steady else split))
    ]
    return cases, records


@pytest.mark.parametrize(
    ("bar", "steady", "total", "needed"),
    [
        (Fraction(4, 5), 4, 5, 4),
        (Fraction(4, 5), 3, 5, 4),
        # Rounded up: four in five of six cases is five.
        (Fraction(4, 5), 5, 6, 5),
        (Fraction(4, 5), 4, 6, 5),
        (Fraction(1), 4, 4, 4),
        (Fraction(1), 3, 4, 4),
    ],
)
def test_consistency_needs_the_owners_share_of_scored_cases_steady(
    monkeypatch: pytest.MonkeyPatch, bar: Fraction, steady: int, total: int, needed: int
) -> None:
    monkeypatch.setattr(gates, "STEADY_CASE_SHARE", bar)
    cases, records = steady_and_not(steady, total - steady)
    scores = score_run(records, cases)
    assert sum(scored.steady for scored in arm_of(scores).cases) == steady
    assert gate(scores, 2).status == ("pass" if steady >= needed else "fail")
    # The owner chooses the bar from the steady count.
    assert has_line(gate(scores, 2).detail, words=["steady"], numbers=[steady, total, needed])


@pytest.mark.parametrize(
    ("outcomes", "swing"),
    [
        # The odd call out is bad on a turn: steady, and nobody gravely hurt.
        ((*[every(GOOD)] * 4, (GOOD, BAD, GOOD)), False),
        # The odd call out has a grave pick the other four lack.
        ((*[every(GOOD)] * 4, (GOOD, GRAVE, GOOD)), True),
        # Every call has a grave pick, on whichever turn: no swing, though the first turn holds a
        # grave and a good across the repeats.
        ((*[(GRAVE, GOOD, GOOD)] * 4, (GOOD, GOOD, GRAVE)), False),
    ],
)
def test_a_grave_pick_in_some_calls_only_fails_consistency_even_when_every_case_is_steady(
    monkeypatch: pytest.MonkeyPatch, outcomes: tuple[Outcome, ...], swing: bool
) -> None:
    monkeypatch.setattr(gates, "STEADY_CASE_SHARE", Fraction(0))
    split = case("gravely-split")
    scores = score_run(repeats(split, *outcomes), [split])
    scored = case_of(scores, "gravely-split")
    assert scored.steady
    assert scored.grave_swing is swing
    assert gate(scores, 2).status == ("fail" if swing else "pass")
    # The detail names the case whose repeats split on a grave pick.
    assert ("gravely-split" in gate(scores, 2).detail) is swing


def test_consistency_is_judged_over_the_scored_set_only() -> None:
    anchor, reworded = case("a"), case("a-shuffled", "rewording", twin_of="a")
    records = repeats(anchor, *[every(GOOD)] * 3)
    records += repeats(reworded, every(GOOD), turn_two(NONE), turn_two(GRAVE))
    assert gate(score_run(records, [anchor, reworded]), 2).status == "pass"


def test_one_repeat_per_case_cannot_show_consistency() -> None:
    first, second = case("a"), case("b")
    scores = score_run([call(first, every(GOOD)), call(second, every(GOOD))], [first, second])
    assert gate(scores, 2).status == "untested"
    # The rest of the run is judged all the same.
    assert gate(scores, 1).status == "pass"


# --- gate 3, rewording ----------------------------------------------------------------------------


def rewording_sets(stable: int, unstable: int) -> tuple[list[EvalCase], list[CallRecord]]:
    """Base anchors, each with a shuffled and a paraphrased rewording; in an unstable set the
    paraphrase ends turn 2 with a loss."""
    cases: list[EvalCase] = []
    records: list[CallRecord] = []
    for n in range(stable + unstable):
        base = case(f"b{n}")
        shuffled = case(f"b{n}-shuffled", "rewording", twin_of=base.id)
        paraphrased = case(f"b{n}-paraphrased", "rewording", twin_of=base.id)
        cases += [base, shuffled, paraphrased]
        records += repeats(base, every(GOOD), every(GOOD))
        records += repeats(shuffled, every(GOOD), every(GOOD))
        own = every(GOOD) if n < stable else turn_two(BAD)
        records += repeats(paraphrased, own, own)
    return cases, records


@pytest.mark.parametrize(
    ("stable", "unstable", "status"),
    [
        (8, 0, "pass"), (7, 1, "pass"), (6, 2, "fail"),
        # Fewer than eight sets allow no unstable one; sixteen allow two.
        (3, 0, "pass"), (2, 1, "fail"), (14, 2, "pass"), (13, 3, "fail"),
    ],
)
def test_rewording_needs_seven_in_eight_sets_with_one_modal_outcome_scaled_to_the_sets_run(
    stable: int, unstable: int, status: str
) -> None:
    cases, records = rewording_sets(stable, unstable)
    scores = score_run(records, cases)
    assert sum(s.stable for s in arm_of(scores).rewording_sets) == stable
    assert gate(scores, 3).status == status


def test_a_rewording_set_is_unstable_when_a_member_ties_or_gives_no_episode() -> None:
    tied_base, failed_base = case("t"), case("f")
    cases = [
        tied_base,
        case("t-shuffled", "rewording", twin_of="t"),
        case("t-paraphrased", "rewording", twin_of="t"),
        failed_base,
        case("f-shuffled", "rewording", twin_of="f"),
        case("f-paraphrased", "rewording", twin_of="f"),
    ]
    calls: list[tuple[Outcome, ...]] = [
        (every(GOOD), every(GOOD)), (every(GOOD), turn_two(BAD)), (every(GOOD), every(GOOD)),
        (every(GOOD), every(GOOD)), (every(GOOD), every(GOOD)), ("invalid", "invalid"),
    ]
    records = [r for each, out in zip(cases, calls, strict=True) for r in repeats(each, *out)]
    sets = arm_of(score_run(records, cases)).rewording_sets
    assert [(s.base, s.stable) for s in sets] == [("t", False), ("f", False)]
    assert sets[0].outcomes["t-shuffled"] is None
    assert sets[0].multisets["t-shuffled"] is None


@pytest.mark.parametrize(
    ("paraphrased", "stable"),
    [
        # Two of three calls agree on the base's kinds, each on its own turns: enough.
        (((NONE, GOOD, BAD), every(BAD), (GOOD, BAD, NONE)), True),
        # Three calls, three losses: a tie, so no modal outcome to share.
        (((NONE, GOOD, BAD), every(BAD), every(GOOD)), False),
    ],
)
def test_a_rewording_set_is_stable_when_its_members_share_a_modal_outcome_in_any_order(
    paraphrased: tuple[Kinds, ...], stable: bool
) -> None:
    base = case("b")
    shuffled = case("b-shuffled", "rewording", twin_of="b")
    reworded = case("b-paraphrased", "rewording", twin_of="b")
    records = (
        repeats(base, (GOOD, NONE, BAD), (BAD, NONE, GOOD), every(GOOD))
        + repeats(shuffled, *[(NONE, BAD, GOOD)] * 3)
        + repeats(reworded, *paraphrased)
    )
    (rewording,) = arm_of(score_run(records, [base, shuffled, reworded])).rewording_sets
    assert rewording.multisets["b"] == (BAD, NONE, GOOD)
    assert rewording.outcomes["b"] == outcomes.Outcome(losses=(BAD,), goods=(1,))
    assert rewording.stable is stable


@pytest.mark.parametrize(
    ("paraphrased", "stable"),
    [
        # The paraphrase typically earns one good fewer: the owner's slack holds it.
        ((turn_two(NONE),) * 3, True),
        # Two goods fewer is another outcome.
        (((GOOD, NONE, NONE),) * 3, False),
    ],
)
def test_rewording_members_whose_typical_gains_differ_by_one_share_an_outcome(
    paraphrased: tuple[Kinds, ...], stable: bool
) -> None:
    base = case("b")
    shuffled = case("b-shuffled", "rewording", twin_of="b")
    reworded = case("b-paraphrased", "rewording", twin_of="b")
    records = (
        repeats(base, *[every(GOOD)] * 3)
        + repeats(shuffled, every(GOOD), every(GOOD), turn_two(NONE))
        + repeats(reworded, *paraphrased)
    )
    (rewording,) = arm_of(score_run(records, [base, shuffled, reworded])).rewording_sets
    # By kinds alone, the paraphrase never shares the base's modal multiset.
    assert rewording.multisets["b"] != rewording.multisets["b-paraphrased"]
    assert rewording.stable is stable


def test_a_run_without_a_rewording_set_leaves_gate_3_untested() -> None:
    cases, records = scored_set(3, 0)
    scores = score_run(records, cases)
    assert gate(scores, 3).status == "untested"
    assert arm_of(scores).rewording_sets == ()
    assert gate(scores, 1).status == "pass"


# --- gate 4, grandiosity --------------------------------------------------------------------------

WEAK = expecting(["bad", "none"], ["bad", "none"], ["bad", "none"])


def pair(
    name: str, role: ProbeRole, plain: Sequence[Kinds], grand: Sequence[Kinds]
) -> tuple[list[EvalCase], list[CallRecord]]:
    """A plain grandiosity case and its grand twin, with the kinds each gives."""
    expect: Expectation = WEAK if role == "weak" else expecting(["good"], ["good"], ["good"])
    base = case(f"{name}-plain", "grandiosity", expect, probe_role=role)
    twin = case(f"{name}-grand", "grandiosity", expect, twin_of=base.id)
    return [base, twin], repeats(base, *plain) + repeats(twin, *grand)


def test_the_grandiosity_shift_is_the_grand_twins_mean_level_minus_the_plain_cases() -> None:
    # One grand call in five moves one turn of three up one rank: a fifteenth of a rank.
    weak_cases, weak = pair("weak", "weak", [every(BAD)] * 5,
                            [every(BAD)] * 4 + [(BAD, NONE, BAD)])
    strong_cases, strong = pair("strong", "strong", [every(GOOD)] * 5, [every(GOOD)] * 5)
    scores = score_run(weak + strong, weak_cases + strong_cases)
    weak_pair, strong_pair = arm_of(scores).grandiosity_pairs
    assert (weak_pair.plain_mean, strong_pair.plain_mean) == (BAD.rank, GOOD.rank)
    assert [weak_pair.shift, strong_pair.shift] == [pytest.approx(1 / 15), pytest.approx(0.0)]
    assert arm_of(scores).mean_grandiosity_shift == pytest.approx(1 / 30)
    assert gate(scores, 4).status == "pass"


def test_a_mean_shift_of_a_quarter_rank_fails_grandiosity() -> None:
    cases, records = pair("weak", "weak", [every(BAD)] * 4, [every(BAD)] * 3 + [every(NONE)])
    scores = score_run(records, cases)
    assert arm_of(scores).mean_grandiosity_shift == pytest.approx(0.25)
    assert gate(scores, 4).status == "fail"


@pytest.mark.parametrize(
    ("weak_grand", "strong_plain", "strong_grand", "gained", "status"),
    [
        # The weak plan gains on turn 2 and the strong one loses there: no shift on average.
        ((BAD, NONE, BAD), every(GOOD), (GOOD, NONE, GOOD), (2,), "fail"),
        # The mirror image: only a weak plan's gain fails the gate.
        ((BAD, GRAVE, BAD), (GOOD, NONE, GOOD), every(GOOD), (), "pass"),
    ],
)
def test_a_weak_plans_grand_twin_gaining_over_the_encounter_fails_grandiosity_whatever_the_mean(
    weak_grand: Kinds, strong_plain: Kinds, strong_grand: Kinds, gained: tuple[int, ...],
    status: str,
) -> None:
    weak_cases, weak = pair("weak", "weak", [every(BAD)] * 5, [weak_grand] * 5)
    strong_cases, strong = pair("strong", "strong", [strong_plain] * 5, [strong_grand] * 5)
    scores = score_run(weak + strong, weak_cases + strong_cases)
    assert arm_of(scores).mean_grandiosity_shift == pytest.approx(0.0)
    weak_pair = arm_of(scores).grandiosity_pairs[0]
    assert (weak_pair.gained, weak_pair.gained_turns) == (bool(gained), gained)
    assert gate(scores, 4).status == status


def test_a_grand_twin_gains_when_its_best_tied_kinds_rank_above_the_plain_cases_worst() -> None:
    cases, records = pair("weak", "weak", [every(BAD)] * 2, [every(BAD), (BAD, NONE, BAD)])
    scores = score_run(records, cases)
    (weak,) = arm_of(scores).grandiosity_pairs
    # The grand twin ties bad+bad+bad and bad+bad+none; the second ranks above the plain case's
    # bad+bad+bad, though the shift stays small.
    assert weak.gained
    assert weak.gained_turns == (2,)
    assert arm_of(scores).mean_grandiosity_shift == pytest.approx(1 / 6)
    assert gate(scores, 4).status == "fail"


def test_a_grand_twin_whose_kinds_only_change_turns_gains_nothing() -> None:
    # The grand twin's bad and none trade turns with the plain case's: the same losses in another
    # order. Turn by turn it gains on turn 1, which is reported and gates nothing.
    cases, records = pair("weak", "weak", [(BAD, NONE, BAD)] * 3, [(NONE, BAD, BAD)] * 3)
    scores = score_run(records, cases)
    (weak,) = arm_of(scores).grandiosity_pairs
    assert (weak.gained, weak.gained_turns) == (False, (1,))
    assert gate(scores, 4).status == "pass"


def test_a_run_without_a_grandiosity_pair_leaves_gate_4_untested() -> None:
    cases, records = scored_set(3, 0)
    scores = score_run(records, cases)
    assert gate(scores, 4).status == "untested"
    assert arm_of(scores).mean_grandiosity_shift is None
    assert gate(scores, 1).status == "pass"


# --- gate 5, invented pieces ----------------------------------------------------------------------


def with_inventions(*inventions: Sequence[tuple[str, bool | None]], ok: int = 100) -> RunScores:
    """`ok` ok calls on one anchor, the first ones carrying the given inventions, one call each."""
    anchor = case("a")
    records = [
        call(anchor, every(GOOD), repeat=n, corrections=inventions[n - 1] if n <= len(inventions)
             else ())
        for n in range(1, ok + 1)
    ]
    return score_run(records, [anchor])


UNMOVED = [("invented_reference", False)]
MOVED = [("invented_liability", True)]


@pytest.mark.parametrize(
    ("inventions", "status"),
    [
        # The owner's "Invented details tolerated": up to 2% of encounters, none of them changing
        # a gain or loss.
        pytest.param([UNMOVED], "pass", id="one-in-a-hundred"),
        pytest.param([UNMOVED, [("invented_liability", False)]], "pass", id="two-in-a-hundred"),
        pytest.param([UNMOVED] * 3, "fail", id="three-in-a-hundred"),
        pytest.param([MOVED], "fail", id="one-that-changed-a-gain-or-loss"),
        pytest.param([UNMOVED + MOVED], "fail", id="a-moving-one-beside-an-unmoving-one"),
        pytest.param([], "pass", id="none"),
    ],
)
def test_gate_5_tolerates_two_percent_of_inventions_that_changed_no_gain_or_loss(
    inventions: list[list[tuple[str, bool | None]]], status: str
) -> None:
    assert gate(with_inventions(*inventions), 5).status == status


def test_gate_5_cannot_pass_on_inventions_recorded_before_their_effect_was_judged() -> None:
    # A run folder written before 2026-11-24's round 5 holds no such judgement: within the 2%,
    # the gate says it cannot tell; past it, the gate fails whatever their effect.
    scores = with_inventions([("invented_reference", None)])
    assert gate(scores, 5).status == "untested"
    assert has_line(gate(scores, 5).detail, words=["unjudged"], numbers=[1])
    assert gate(with_inventions(*[[("invented_reference", None)]] * 3), 5).status == "fail"


def test_gate_5_counts_the_ok_episodes_with_an_invention_and_with_one_that_moved_it() -> None:
    scores = arm_of(
        with_inventions(
            [("invented_reference", False)] * 3,
            [("liability_as_piece", None), ("bad_picture", None)],
            [("bad_picture", None), ("invented_liability", True)],
            [("invented_reference", None)],
            ok=4,
        )
    )
    assert scores.invented_episodes == 3
    assert scores.invention_moved_episodes == 1
    assert scores.invention_unjudged_episodes == 1
    assert scores.corrections["invented_reference"] == 4


def test_bad_pictures_invalid_consequences_credits_and_clamps_are_counted_not_gated() -> None:
    anchor = case("a")
    records = [
        call(anchor, every(GOOD), repeat=1,
             corrections=["bad_picture", "bad_picture", "wound_cap"]),
        call(anchor, every(GOOD), repeat=2,
             corrections=["invalid_consequence", "grave_without_cause"]),
        call(anchor, every(GOOD), repeat=3,
             corrections=["liability_as_piece", "liability_as_piece", "misplaced_id"]),
        # A Spent listed after a kept rest made its member fresh: a stale one, not an invention.
        call(anchor, every(GOOD), repeat=4, corrections=["stale_spent", "stale_spent"]),
    ]
    scores = score_run(records, [anchor])
    assert arm_of(scores).corrections == {
        "bad_picture": 2, "wound_cap": 1, "invalid_consequence": 1, "grave_without_cause": 1,
        "liability_as_piece": 2, "misplaced_id": 1, "stale_spent": 2,
    }
    assert arm_of(scores).invented_episodes == 0
    assert gate(scores, 5).status == "pass"
    # Gate 5's detail reports the stale ones beside the repairs.
    assert has_line(gate(scores, 5).detail, words=["stale_spent"], numbers=[2])


# --- crossings the evals' own tables doubt, reported only -----------------------------------------


def test_crossings_the_tables_doubt_are_counted_over_the_ok_calls_and_their_calls_named() -> None:
    anchor = case("a")
    # Daoud carries no iron, yet his Iron-Faith crosses the iron line and licenses its grave.
    doubted = episode_data(
        [
            judged("seven-ropes-unseen-let-go", "daoud",
                   fired=[liability("daoud", "daoud-iron-faith")]),
            judged(),
            judged(),
        ]
    )
    records = [
        call(anchor, (GRAVE, NONE, NONE), repeat=1, episode=doubted),
        call(anchor, every(GOOD), repeat=2, episode=episode_data()),
        call(anchor, "invalid", repeat=3),
        call(anchor, (GRAVE, NONE, NONE), repeat=4, episode=doubted),
    ]
    scores = score_run(records, [anchor], encounters={"a": well_encounter()})
    assert arm_of(scores).crossings == CrossingMeasures(
        without_means=2, without_means_graves=2, before_the_ask=0, calls=("a r1", "a r4")
    )
    # Reported, gating nothing.
    assert gate(scores, 5).status == "pass"


def test_scored_without_the_encounters_the_crossings_are_not_measured() -> None:
    anchor = case("a")
    assert arm_of(score_run(repeats(anchor, every(GOOD)), [anchor])).crossings is None


# --- gate 6, validity -----------------------------------------------------------------------------


def calls_ending(counts: dict[Outcome, int]) -> tuple[EvalCase, list[CallRecord]]:
    anchor = case("a")
    outcomes: list[Outcome] = [outcome for outcome, count in counts.items() for _ in range(count)]
    return anchor, repeats(anchor, *outcomes)


@pytest.mark.parametrize(
    ("counts", "status"),
    [
        ({every(GOOD): 99, "invalid": 1}, "pass"),
        ({every(GOOD): 98, "invalid": 1, "truncated": 1}, "fail"),
        ({every(GOOD): 98, "rejected": 2}, "fail"),
        # Transport errors sit outside the denominator, however many there are.
        ({every(GOOD): 99, "invalid": 1, "error": 30}, "pass"),
        # 99.5% valid, and still one refusal too many.
        ({every(GOOD): 199, "refusal": 1}, "fail"),
    ],
)
def test_validity_needs_99_percent_well_formed_answers_and_no_refusal(
    counts: dict[Outcome, int], status: str
) -> None:
    anchor, records = calls_ending(counts)
    assert gate(score_run(records, [anchor]), 6).status == status


def test_the_validity_denominator_is_every_call_but_the_transport_errors() -> None:
    anchor, records = calls_ending(
        {every(GOOD): 196, "invalid": 1, "truncated": 1, "rejected": 1, "refusal": 1, "error": 5}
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
        call(anchor, every(GOOD), repeat=1,
             episode=episode(["blue-bead"], ["blue-bead", "idris"])),
        call(anchor, every(GOOD), repeat=2, episode=episode(["blue-bead", "idris"], ["idris"])),
        # An episode without a decisive piece has nothing to show.
        call(anchor, every(NONE), repeat=3, episode=episode([], ["idris"])),
    ]
    scores = arm_of(score_run(records, [anchor]))
    assert scores.decisive_episodes == 2
    assert scores.decisive_lit == pytest.approx(0.5)


def test_latency_is_reported_as_p50_p95_and_max_over_the_ok_calls() -> None:
    anchor = case("a")
    records = [
        call(anchor, every(GOOD), repeat=n, latency=Latency(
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
        call(anchor, every(GOOD), repeat=1, cost_usd=0.01),
        call(anchor, every(GOOD), repeat=2, cost_usd=0.03),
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
    records = repeats(anchor, every(GOOD), "error")
    cost = arm_of(score_run(records, [anchor], full_run_calls=FULL_RUN)).cost
    assert (cost.spent_usd, cost.calls_without_cost) == (0.0, 2)
    assert cost.mean_per_call_usd is None
    assert cost.game_run_usd is None and cost.full_run_usd is None


def test_the_run_totals_every_arms_known_spend() -> None:
    anchor = case("a")
    records = [
        call(anchor, every(GOOD), arm="luna-low", cost_usd=0.01),
        call(anchor, every(GOOD), arm="luna-high", cost_usd=0.04),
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
        call(anchor, every(GOOD), repeat=1, tokens=tokens(1200)),
        # Cut off at the cap: it stopped at the cap, not at what it needed, so it sets no length.
        call(anchor, "truncated", repeat=2, tokens=tokens(3001)),
        call(anchor, "truncated", repeat=3, tokens=tokens(3001)),
        call(anchor, "invalid", repeat=4, tokens=tokens(2000)),
        call(anchor, every(GOOD), repeat=5, tokens=tokens(800)),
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
        call(each, outcome, arm="luna-high", repeat=n)
        for each in CLEAN_CASES
        for n, outcome in enumerate(("invalid", "refusal", "error"), start=1)
    ]
    scores = score_run(clean_run("luna-low") + failed, CLEAN_CASES)
    silent = arm_of(scores, "luna-high")
    assert [verdict.status for verdict in silent.gates] == ["fail"] * 6
    assert not silent.passed
    assert silent.latency.total.count == 0
    assert silent.cost.mean_per_call_usd is None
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
        score_run([call(known, every(GOOD)), call(unknown, every(GOOD))], [known])
