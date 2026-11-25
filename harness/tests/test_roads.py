"""The simulator's road loop, played in-process on the rehearsal judge with no pause."""

import json
from functools import partial
from pathlib import Path

from narrative_rogue.api.stand_ins import rehearsal

import roads


async def test_whole_roads_are_played_to_their_end(tmp_path: Path) -> None:
    report = await roads.play(
        tmp_path, runs=3, seed=5, style="mixed", crew="pick",
        model_for=partial(rehearsal, pause_s=0), episodes=1, judge="rehearsal",
    )
    assert report["runs"] == 3
    assert sum(report["ended"].values()) == 3
    assert report["ended"]["stuck"] == 0
    assert report["violations"] == []
    assert report["spend"]["dollars"] == 0
    assert report["spend"]["calls"] >= report["tellings"] > 0
    assert report["reached"][0] == 3
    assert len(report["per_threshold"]) == report["road_length"]
    for run in report["runs_detail"]:
        assert run["end"] in ("arrived", "too-few-walk")
        assert 1 <= run["crossed"] <= report["road_length"]
    assert (tmp_path / "runs").is_dir()
    episodes = list((tmp_path / "episodes").glob("*.md"))
    assert len(episodes) == 1 and "## " in episodes[0].read_text()


async def test_the_same_seeds_play_the_same_roads(tmp_path: Path) -> None:
    def summary(report: dict) -> list:
        return [(r["seed"], r["player"], r["end"], r["crossed"], r["lost"])
                for r in report["runs_detail"]]

    kwargs = dict(runs=2, seed=11, style="random", crew="randomize",
                  model_for=partial(rehearsal, pause_s=0), episodes=0, judge="rehearsal")
    first = await roads.play(tmp_path / "a", **kwargs)
    second = await roads.play(tmp_path / "b", **kwargs)
    assert summary(first) == summary(second)


def test_the_report_and_summary_are_written(tmp_path: Path) -> None:
    report = {"runs": 1, "judge": "rehearsal", "style": "bold", "road_length": 2,
              "ended": {"arrived": 1, "too-few-walk": 0, "stuck": 0}, "reached": [1, 1, 1],
              "crossed_mean": 2.0, "lost_mean": 0.0, "tellings": 2, "untold": 0, "retold": 0,
              "refused": {}, "violations": [], "spend": {"calls": 2, "dollars": 0.0,
                                                         "unreported": 0},
              "per_threshold": [{"index": 0, "gained": 1, "lost": 0, "stayed_behind": 0},
                                {"index": 1, "gained": 0, "lost": 1, "stayed_behind": 0}],
              "runs_detail": []}
    roads.write_report(tmp_path, report)
    assert json.loads((tmp_path / "report.json").read_text()) == report
    summary = (tmp_path / "summary.md").read_text()
    assert "arrived" in summary and "Violations: none" in summary
