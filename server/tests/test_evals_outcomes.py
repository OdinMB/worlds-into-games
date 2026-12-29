"""A case's outcome under the owner's one-gain slack ("Steady enough", concept/decisions.md,
2026-11-24): two calls end the same way when their losses (bad and grave picks) match and their
gains differ by at most one; a case's modal outcome is the group of calls that end the same way
held by the most calls, its typical goods the good counts those calls give most often; and a set of
cases agrees when their modal outcomes share their losses and their typical goods lie within one.

Calls are written as their three turns' kinds; nothing here reads a record."""

import pytest

from tests.evals_support import BAD, GOOD, GRAVE, NONE, Kinds, every
from worlds_into_games.evals.outcomes import (
    Outcome,
    outcome_modal,
    outcomes_agree,
)
from worlds_into_games.evals.picks import PickKind

# --- one outcome ----------------------------------------------------------------------------------


def test_an_outcome_holds_a_call_with_its_losses_in_any_order_and_a_good_count_it_spans() -> None:
    one_or_two = Outcome(losses=(BAD,), goods=(1, 2))
    assert one_or_two.holds((GOOD, NONE, BAD))
    assert one_or_two.holds((BAD, GOOD, GOOD))
    # No good is outside the span, and so is a second loss or a grave in the bad's place.
    assert not one_or_two.holds((BAD, NONE, NONE))
    assert not one_or_two.holds((BAD, BAD, GOOD))
    assert not one_or_two.holds((GRAVE, GOOD, GOOD))


# --- a case's modal outcome -----------------------------------------------------------------------


def test_calls_whose_losses_match_and_goods_differ_by_one_end_the_same_way() -> None:
    modal = outcome_modal([(BAD, NONE, GOOD), (GOOD, BAD, GOOD), (NONE, GOOD, BAD)])
    assert modal.value == Outcome(losses=(BAD,), goods=(1, 2))
    assert modal.count == 3
    assert modal.typical == (1,)


@pytest.mark.parametrize(
    "calls",
    [
        # A loss more is another outcome, whatever the goods.
        pytest.param([every(NONE), (BAD, NONE, NONE)], id="a-loss-more"),
        # A grave in a bad's place is another outcome.
        pytest.param([(BAD, GOOD, GOOD), (GRAVE, GOOD, GOOD)], id="grave-for-bad"),
        # Two goods apart is another outcome.
        pytest.param([every(NONE), (GOOD, GOOD, NONE)], id="two-goods-apart"),
    ],
)
def test_calls_with_other_losses_or_goods_two_apart_leave_no_modal_outcome_in_a_tie(
    calls: list[Kinds],
) -> None:
    modal = outcome_modal(calls)
    assert modal.value is None
    assert modal.tie
    assert modal.count == 1
    assert modal.typical == ()


def test_the_modal_outcome_is_the_one_holding_the_most_calls() -> None:
    calls = [every(GOOD), every(GOOD), every(GOOD), (GOOD, NONE, NONE), (BAD, GOOD, GOOD)]
    modal = outcome_modal(calls)
    # Three goods three times, one good once: two apart, so not one outcome.
    assert modal.value == Outcome(losses=(), goods=(3,))
    assert (modal.count, modal.typical, modal.tie) == (3, (3,), False)


def test_outcomes_sharing_calls_resolve_to_the_one_with_fewer_goods() -> None:
    # No goods, one, one, one and two: either side of the single goods holds four calls, and the
    # two outcomes share three of them, so the case is not split; worst first, as in every tie.
    calls = [every(NONE), (GOOD, NONE, NONE), (NONE, GOOD, NONE), (NONE, NONE, GOOD),
             (GOOD, GOOD, NONE)]
    modal = outcome_modal(calls)
    assert modal.top == (Outcome(losses=(), goods=(0, 1)), Outcome(losses=(), goods=(1, 2)))
    assert modal.value == Outcome(losses=(), goods=(0, 1))
    assert (modal.count, modal.typical, modal.tie) == (4, (1,), False)


def test_outcomes_sharing_no_call_tie() -> None:
    calls = [every(NONE), every(NONE), every(GOOD), every(GOOD)]
    modal = outcome_modal(calls)
    assert modal.top == (Outcome(losses=(), goods=(0,)), Outcome(losses=(), goods=(3,)))
    assert modal.value is None and modal.tie


def test_an_outcome_is_written_with_the_goods_its_calls_give() -> None:
    # Every call has one good: the outcome is one good, not "none or one" or "one or two".
    modal = outcome_modal([(GOOD, NONE, NONE)] * 3)
    assert modal.value == Outcome(losses=(), goods=(1,))
    assert (modal.count, modal.tie) == (3, False)


def test_the_typical_goods_are_those_the_modal_outcomes_calls_give_most_often() -> None:
    one_good, two_goods = (GOOD, NONE, NONE), (GOOD, GOOD, NONE)
    assert outcome_modal([every(NONE), *[one_good] * 4]).typical == (1,)
    assert outcome_modal([one_good, one_good, two_goods, two_goods]).typical == (1, 2)


def test_no_call_leaves_no_modal_outcome() -> None:
    modal = outcome_modal([])
    assert (modal.value, modal.count, modal.top, modal.typical, modal.tie) == (
        None, 0, (), (), False,
    )


@pytest.mark.parametrize(
    ("outcome", "label"),
    [
        (Outcome(losses=(), goods=(3,)), "no loss, 3 good"),
        (Outcome(losses=(BAD,), goods=(1, 2)), "bad, 1-2 good"),
        (Outcome(losses=(GRAVE, BAD), goods=(0,)), "grave + bad, no good"),
    ],
)
def test_an_outcome_reads_as_its_losses_then_its_goods(outcome: Outcome, label: str) -> None:
    assert outcome.label == label


# --- cases that agree -----------------------------------------------------------------------------


def members(*typical: tuple[tuple[PickKind, ...], tuple[int, ...]]) -> list[
    tuple[Outcome, tuple[int, ...]] | None
]:
    """Cases given as their losses and typical goods, each with an outcome spanning them."""
    return [
        (Outcome(losses=losses, goods=(min(goods), max(goods))), goods)
        for losses, goods in typical
    ]


@pytest.mark.parametrize(
    ("cases", "agree"),
    [
        (members(((BAD,), (1,)), ((BAD,), (1,))), True),
        # One good apart, the owner's slack.
        (members(((), (2,)), ((), (3,)), ((), (2, 3))), True),
        # Two goods apart over the set.
        (members(((), (1,)), ((), (2,)), ((), (3,))), False),
        (members(((BAD,), (1,)), ((), (1,))), False),
        ([*members(((), (3,))), None], False),
    ],
)
def test_cases_agree_when_their_losses_match_and_their_typical_goods_lie_within_one(
    cases: list[tuple[Outcome, tuple[int, ...]] | None], agree: bool
) -> None:
    assert outcomes_agree(cases) is agree


def test_cases_with_strays_on_either_side_still_agree_on_their_typical_goods() -> None:
    # Each case's modal outcome takes in one stray call, on opposite sides; most calls of both
    # give one good.
    base = outcome_modal([every(NONE), *[(GOOD, NONE, NONE)] * 4])
    reworded = outcome_modal([(GOOD, NONE, NONE), (GOOD, NONE, NONE), (GOOD, GOOD, NONE)])
    assert base.value is not None and reworded.value is not None
    assert outcomes_agree([(base.value, base.typical), (reworded.value, reworded.typical)])
