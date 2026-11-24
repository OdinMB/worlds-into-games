"""A run's call records as files: calls.jsonl and grader.jsonl hold one record per line; a line in
the format these files have always had reads back and is written again unchanged; a line that is
no record is named; and the spend over any kind of call record."""

import json
from pathlib import Path
from typing import Any

import pytest

from narrative_rogue.evals.grader_records import GraderRecord
from narrative_rogue.evals.measured import MeasuredCall, append_record, read_records, spend_of
from narrative_rogue.evals.records import CallRecord

# One line of each file as the bake-off has always written it, every field set.
CALL_LINE: dict[str, Any] = {
    "arm": "luna-low", "role": "candidate", "model": "gpt-6-luna", "called_model": "gpt-6-luna",
    "effort": "low", "prompt_version": "v1", "case": "anchor", "category": "anchor", "repeat": 2,
    "status": "ok", "attempts": 1, "grade": "success", "stop_reason": None, "error": None,
    "raw_episode": {"judgement": {"grade": "triumph"}},
    "episode": {"judgement": {"grade": "success"}},
    "corrections": [{"kind": "bad_picture", "where": "turn 1", "detail": "unknown picture"}],
    "members_lost": ["ex-bilal"], "items_gone": ["ex-water-skin"],
    "tokens": {"input": 5000, "cache_read": 1000, "cache_write": 0, "output": 2100,
               "reasoning": 400},
    "cost_usd": 0.0016,
    "latency": {"first_token_s": 1.5, "first_text_s": 2.0, "first_beat_s": 2.5, "total_s": 9.0},
}  # fmt: skip
GRADER_LINE: dict[str, Any] = {
    "arm": "luna-low", "role": "candidate", "case": "anchor", "category": "anchor", "repeat": 2,
    "model": "gpt-6-sol", "called_model": "gpt-6-sol", "effort": "high", "status": "ok",
    "attempts": 2, "arbiter_grade": "success", "band": ["mixed", "success"],
    "grader_grade": "mixed", "fair": True, "why": "Fits the facts.", "error": None,
    "tokens": {"input": 7000, "cache_read": 0, "cache_write": 7000, "output": 1500,
               "reasoning": 1200},
    "cost_usd": 0.0321,
}  # fmt: skip


def lines_of(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize(
    ("line", "kind"),
    [(CALL_LINE, CallRecord), (GRADER_LINE, GraderRecord)],
    ids=["calls.jsonl", "grader.jsonl"],
)
def test_a_line_already_written_reads_back_and_is_written_again_unchanged(
    tmp_path: Path, line: dict[str, Any], kind: type[MeasuredCall]
) -> None:
    path = tmp_path / "records.jsonl"
    path.write_text(json.dumps(line) + "\n", encoding="utf-8")
    (record,) = read_records(path, kind)
    assert isinstance(record, kind)
    again = tmp_path / "again.jsonl"
    append_record(again, record)
    append_record(again, record)
    assert lines_of(again) == [line, line]


def test_a_call_line_written_before_first_text_was_timed_still_reads(tmp_path: Path) -> None:
    path = tmp_path / "calls.jsonl"
    older = {**CALL_LINE, "latency": {"first_token_s": 1.5, "first_beat_s": 2.5, "total_s": 9.0}}
    path.write_text(json.dumps(older) + "\n", encoding="utf-8")
    (record,) = read_records(path, CallRecord)
    assert record.latency is not None
    assert record.latency.first_text_s is None
    assert record.latency.first_beat_s == 2.5


def test_a_call_line_written_before_items_gone_was_recorded_still_reads(tmp_path: Path) -> None:
    path = tmp_path / "calls.jsonl"
    older = {key: value for key, value in CALL_LINE.items() if key != "items_gone"}
    path.write_text(json.dumps(older) + "\n", encoding="utf-8")
    (record,) = read_records(path, CallRecord)
    assert record.items_gone == ()
    assert record.members_lost == ("ex-bilal",)


def test_a_line_that_is_no_record_is_named_by_its_number(tmp_path: Path) -> None:
    path = tmp_path / "calls.jsonl"
    broken = {**CALL_LINE, "status": "lost"}
    path.write_text(
        "\n".join([json.dumps(CALL_LINE), "", json.dumps(broken)]) + "\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="line 3"):
        read_records(path, CallRecord)


def test_spend_adds_the_reported_costs_and_counts_the_calls_that_reported_none() -> None:
    calls = [
        CallRecord.model_validate({**CALL_LINE, "cost_usd": cost}) for cost in (0.01, None, 0.03)
    ]
    gradings = [
        GraderRecord.model_validate({**GRADER_LINE, "cost_usd": cost}) for cost in (None, 0.5)
    ]
    spent, unreported = spend_of([*calls, *gradings])
    assert spent == pytest.approx(0.54)
    assert unreported == 2
    assert spend_of([]) == (0.0, 0)
