"""A run's call records as files: calls.jsonl and grader.jsonl hold one record per line; a line in
the format these files have since picks replaced the grade reads back and is written again
unchanged, and a grade-era call line is refused; an ok call records the pick each turn kept; a line
that is no record is named; and the spend over any kind of call record."""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.arbiter_support import dune_encounter, make_episode
from worlds_into_games.arbiter.consequences import AppliedConsequence
from worlds_into_games.arbiter.corrections import Correction
from worlds_into_games.arbiter.resolve import ArbiterFailure, Resolution, Timing
from worlds_into_games.evals.grader_records import GraderRecord
from worlds_into_games.evals.measured import MeasuredCall, append_record, read_records, spend_of
from worlds_into_games.evals.picks import PickKind, TurnPick
from worlds_into_games.evals.records import CallKey, CallRecord, record_of

# One line of each file as the bake-off writes it, every field set.
CALL_LINE: dict[str, Any] = {
    "arm": "luna-low", "role": "candidate", "model": "gpt-6-luna", "called_model": "gpt-6-luna",
    "effort": "low", "prompt_version": "v1", "case": "anchor", "category": "anchor", "repeat": 2,
    "status": "ok", "attempts": 1,
    "picks": [
        {"entry": "singing-dune-name-carried", "kind": "good"},
        {"entry": None, "kind": "none"},
        {"entry": "singing-dune-sand-swallowed", "kind": "bad"},
    ],
    "stop_reason": None, "error": None,
    "raw_episode": {"judgement": {"turns": [{"consequence": "singing-dune-whistler-taken"}]}},
    "episode": {"judgement": {"turns": [{"consequence": None}]}},
    "corrections": [
        {"kind": "bad_picture", "where": "turn 1", "detail": "unknown picture",
         "moved_outcome": None},
        {"kind": "invented_liability", "where": "judgement.turns[1].fired[0]",
         "detail": "dropped", "moved_outcome": True},
    ],
    "members_lost": ["ex-bilal"], "items_gone": ["ex-water-skin"],
    "tokens": {"input": 5000, "cache_read": 1000, "cache_write": 0, "output": 2100,
               "reasoning": 400},
    "cost_usd": 0.0016,
    "latency": {"first_token_s": 1.5, "first_text_s": 2.0, "first_beat_s": 2.5, "total_s": 9.0},
}  # fmt: skip
GRADER_LINE: dict[str, Any] = {
    "arm": "luna-low", "role": "candidate", "case": "anchor", "category": "anchor", "repeat": 2,
    "model": "gpt-6-sol", "called_model": "gpt-6-sol", "effort": "high", "status": "ok",
    "attempts": 2, "arbiter_kinds": ["good", "none", "bad"],
    "expect": [["singing-dune-name-carried", "none"], ["none"], ["bad", "grave"]],
    "expected_kinds": [["none", "good"], ["none"], ["grave", "bad"]],
    "grader_kinds": ["good", "bad", "bad"], "fair": True, "why": "Fits the facts.", "error": None,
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


def test_a_call_line_written_before_inventions_were_judged_reads_their_effect_unknown(
    tmp_path: Path,
) -> None:
    path = tmp_path / "calls.jsonl"
    corrections = [{"kind": "invented_reference", "where": "turns[0].beats[0]", "detail": "d"}]
    path.write_text(json.dumps({**CALL_LINE, "corrections": corrections}) + "\n", "utf-8")
    (record,) = read_records(path, CallRecord)
    assert [c.moved_outcome for c in record.corrections] == [None]


def test_a_call_line_from_the_grade_era_is_refused(tmp_path: Path) -> None:
    """Rescoring a run judged by grades against picks would mean nothing, so `score` stops at
    reading its calls."""
    path = tmp_path / "calls.jsonl"
    graded = {key: value for key, value in CALL_LINE.items() if key != "picks"}
    path.write_text(json.dumps({**graded, "grade": "success"}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="grade"):
        read_records(path, CallRecord)


KEY = CallKey(
    arm="luna-low", role="candidate", model="gpt-6-luna", called_model="gpt-6-luna",
    effort="low", prompt_version="v1", case="anchor", category="anchor", repeat=1,
)
TIMING = Timing(first_token_s=None, first_text_s=None, first_beat_s=None, total_s=1.0)


def test_an_ok_call_records_each_turns_kept_pick_and_none_where_a_turn_kept_none() -> None:
    encounter = dune_encounter()
    gift = encounter.consequence("singing-dune-name-carried")
    wound = encounter.consequence("singing-dune-sand-swallowed")
    assert gift is not None and wound is not None
    episode = make_episode()
    resolution = Resolution(
        raw_episode=episode, episode=episode, corrections=(),
        consequences=(
            AppliedConsequence(turn=1, entry=gift, target=None),
            AppliedConsequence(turn=3, entry=wound, target="tariq"),
        ),
        members_lost=(), items_gone=(), usage=None, timing=TIMING,
    )
    record = record_of(KEY, resolution, attempts=1)
    assert record.picks == (
        TurnPick(entry="singing-dune-name-carried", kind=PickKind.good),
        TurnPick(entry=None, kind=PickKind.none),
        TurnPick(entry="singing-dune-sand-swallowed", kind=PickKind.bad),
    )


@pytest.mark.parametrize("moved", [True, False, None])
def test_an_ok_call_records_whether_each_dropped_invention_changed_the_outcome(
    moved: bool | None,
) -> None:
    episode = make_episode()
    dropped = Correction("invented_liability", "judgement.turns[1].fired[0]", "dropped", moved)
    resolution = Resolution(
        raw_episode=episode, episode=episode, corrections=(dropped,), consequences=(),
        members_lost=(), items_gone=(), usage=None, timing=TIMING,
    )
    (recorded,) = record_of(KEY, resolution, attempts=1).corrections
    assert (recorded.kind, recorded.moved_outcome) == ("invented_liability", moved)


def test_a_failed_call_records_no_picks() -> None:
    failure = ArbiterFailure(
        "invalid", stop_reason="end_turn", usage=None, timing=TIMING, detail="no JSON"
    )
    assert record_of(KEY, failure, attempts=1).picks is None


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
