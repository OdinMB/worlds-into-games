"""The simulator's road loop, played in-process on the rehearsal judge with no pause."""

import json
from collections import Counter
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
    assert report["actions"]["recon"] > 0
    assert len(report["per_threshold"]) == report["road_length"]
    assert report["ended"]["left"] == 0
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
    roads.write_report(tmp_path, report)
    assert json.loads((tmp_path / "report.json").read_text()) == report
    summary = (tmp_path / "summary.md").read_text()
    assert "arrived" in summary and "Violations: none" in summary


ACTIONS = [
    {"id": "barter", "cost": 1, "effect": {"kind": "trade", "gains": ["g1", "g2"]}},
    {"id": "listen", "cost": 0, "effect": {"kind": "recon", "reveals": "clue", "ahead": 2}},
    {"id": "salve", "cost": 1, "effect": {"kind": "tend", "scope": "one"}},
    {"id": "sit", "cost": 1, "effect": {"kind": "learn", "teaches": ["c1"]}},
]


def _view(*, taken: tuple[str, ...] = (), up: int = 0, clues: int = 0, ahead_up: int = 0,
          ahead_clues: int = 0) -> dict:
    """A run view at a resting place with the given actions taken, and so many parts face-up
    and clues heard of the threshold ahead and of one later threshold."""
    def found(face_up: int, heard: int) -> dict:
        return {"face_up": [{"slot": "asks"}] * face_up,
                "clues": [{"wording": f"clue {i}", "place": "p"} for i in range(heard)]}

    return {
        "next": found(up, clues),
        "ahead": [{"index": 4, **found(ahead_up, ahead_clues)}] if ahead_up or ahead_clues else [],
        "rest": {"actions": [{**a, "taken": a["id"] in taken} for a in ACTIONS],
                 "actions_left": 3 - len(taken), "closed": False},
    }


def _acting(action: str, paid: str | None = None) -> tuple[str, dict]:
    return "rest/action", {"action": action, "paid": paid}


def test_actions_that_keep_their_promises_show_no_problem() -> None:
    recon = _acting("listen")
    assert roads._action_problems(recon, _view(), _view(taken=("listen",), clues=1)) == []
    assert roads._action_problems(recon, _view(), _view(taken=("listen",), ahead_up=1)) == []
    trade = _acting("barter", "s1")
    assert roads._action_problems(trade, _view(taken=("salve",)),
                                  _view(taken=("salve", "barter"))) == []
    exchange = ("exchange", {"member": "b", "item": None})
    assert roads._action_problems(exchange, _view(), _view()) == []


def test_a_recon_that_revealed_nothing_new_is_flagged() -> None:
    before = _view(clues=1, ahead_up=1)
    assert roads._action_problems(_acting("listen"), before,
                                  _view(taken=("listen",), clues=1, ahead_up=1))


def test_a_visit_with_more_than_three_actions_is_flagged() -> None:
    before = _view(taken=("listen", "salve", "sit"))
    after = _view(taken=("listen", "salve", "sit", "barter"))
    assert roads._action_problems(_acting("barter", "s1"), before, after)


def test_each_request_is_tallied_by_kind_with_the_items_paid_and_gained() -> None:
    tally: Counter[str] = Counter()
    before = _view()
    for request in (_acting("barter", "s1"), _acting("listen"), _acting("sit", "g1"),
                    ("exchange", {"member": "b", "item": None})):
        roads._tally(tally, request, before)
    assert {kind: tally[kind] for kind in ("trade", "recon", "tend", "learn", "exchange")} == \
        {"trade": 1, "recon": 1, "tend": 0, "learn": 1, "exchange": 1}
    assert (tally["items_paid"], tally["items_gained"]) == (2, 2)
