"""The gate table: every arm's row of nine gates (1-6 as scored, 7 pending the owner, 8 and 9
reported), and the decision rule's ranking of the candidate arms that passed gates 1-6, by mean
cost per call and then p50 latency, which never ranks a reference arm."""

import pytest

from tests.evals_support import CLEAN_CASES, call, clean_run
from worlds_into_games.evals.arms import ARMS
from worlds_into_games.evals.gate_table import gate_table
from worlds_into_games.evals.scoring import score_run


def test_the_gate_table_shows_all_nine_gates_for_every_arm() -> None:
    scores = score_run(clean_run("luna-low") + clean_run("luna-high"), CLEAN_CASES)
    table = gate_table(scores)
    assert [row.arm for row in table.rows] == ["luna-low", "luna-high"]
    for row in table.rows:
        assert [cell.gate for cell in row.cells] == list(range(1, 10))
        statuses = [cell.status for cell in row.cells]
        assert statuses == ["pass"] * 6 + ["pending owner", "reported", "reported"]
        assert row.passed


def test_passing_candidate_arms_are_ranked_by_cost_then_p50_latency() -> None:
    records = (
        clean_run("luna-low", cost_usd=0.02, total_s=3.0)
        + clean_run("luna-medium", cost_usd=0.01, total_s=9.0)
        + clean_run("luna-high", cost_usd=0.01, total_s=4.0)
        # The cheapest and fastest, but it invented a piece (an arm of an older run, which the
        # registry no longer has).
        + clean_run("retired-arm", cost_usd=0.001, total_s=1.0, corrections=["invented_reference"])
    )
    table = gate_table(score_run(records, CLEAN_CASES))
    assert [ranked.arm for ranked in table.ranking] == ["luna-high", "luna-medium", "luna-low"]
    assert table.ranking[0].mean_cost_per_call_usd == pytest.approx(0.01)
    assert table.ranking[0].p50_total_s == pytest.approx(4.0)
    inventing = next(row for row in table.rows if row.arm == "retired-arm")
    assert not inventing.passed


def test_a_reference_arm_is_in_the_table_but_never_ranked() -> None:
    references = [name for name, arm in ARMS.items() if arm.role == "reference"]
    assert references
    records = clean_run("luna-low", cost_usd=0.02)
    for name in references:
        # Cheaper and faster than the candidate, and passing every gate.
        records += clean_run(name, role=ARMS[name].role, cost_usd=0.001, total_s=1.0)
    table = gate_table(score_run(records, CLEAN_CASES))
    for name in references:
        row = next(row for row in table.rows if row.arm == name)
        assert row.role == "reference"
        assert row.passed
    assert [ranked.arm for ranked in table.ranking] == ["luna-low"]


def test_an_arm_without_a_single_ok_call_has_its_row_and_is_never_ranked() -> None:
    failed = [
        call(each, outcome, arm="luna-high", repeat=n)
        for each in CLEAN_CASES
        for n, outcome in enumerate(("invalid", "refusal", "error"), start=1)
    ]
    table = gate_table(score_run(clean_run("luna-low") + failed, CLEAN_CASES))
    silent = next(row for row in table.rows if row.arm == "luna-high")
    assert not silent.passed
    assert [cell.status for cell in silent.cells[:6]] == ["fail"] * 6
    assert [ranked.arm for ranked in table.ranking] == ["luna-low"]
