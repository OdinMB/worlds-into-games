"""What a simulated run writes."""

import json
from pathlib import Path

import report


def test_the_report_and_summary_are_written(tmp_path: Path) -> None:
    written = {"world": "a_world", "runs": 1, "judge": "rehearsal", "style": "bold",
               "road_length": 2,
               "ended": {"arrived": 1, "too-few-walk": 0, "left": 0, "stuck": 0},
               "reached": [1, 1, 1],
               "crossed_mean": 2.0, "lost_mean": 0.0, "tellings": 2, "untold": 0, "retold": 0,
               "refused": {}, "violations": [], "spend": {"calls": 2, "dollars": 0.0,
                                                          "unreported": 0},
               "actions": {"trade": 1, "recon": 2, "tend": 0, "learn": 1, "exchange": 1,
                           "items_paid": 2, "items_gained": 2, "refused": {}},
               "per_threshold": [{"index": 0, "gained": 1, "lost": 0, "stayed_behind": 0},
                                 {"index": 1, "gained": 0, "lost": 1, "stayed_behind": 0}],
               "runs_detail": []}
    report.write_report(tmp_path, written)
    assert json.loads((tmp_path / "report.json").read_text()) == written
    summary = (tmp_path / "summary.md").read_text()
    assert "arrived" in summary and "Violations: none" in summary
