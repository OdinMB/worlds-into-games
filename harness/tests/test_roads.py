"""The simulator's road loop, played in-process on the rehearsal judge with no pause."""

from collections import Counter
from functools import partial
from pathlib import Path

import pytest
from worlds_into_games.api.rehearsal import rehearsal

import roads
import simulate


@pytest.mark.parametrize("world", simulate.WORLDS)
async def test_whole_roads_are_played_to_their_end(tmp_path: Path, world: str) -> None:
    report = await roads.play(
        tmp_path, runs=3, seed=5, style="mixed", crew="pick",
        model_for=partial(rehearsal, pause_s=0), episodes=1, judge="rehearsal", world=world,
    )
    assert (report["world"], report["runs"]) == (world, 3)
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
    async def played(out: Path) -> list:
        report = await roads.play(
            out, runs=2, seed=11, style="random", crew="randomize",
            model_for=partial(rehearsal, pause_s=0), episodes=0, judge="rehearsal",
        )
        return [(r["seed"], r["player"], r["end"], r["crossed"], r["lost"])
                for r in report["runs_detail"]]

    assert await played(tmp_path / "a") == await played(tmp_path / "b")


ACTIONS = [
    {"id": "barter", "cost": 1, "effect": {"kind": "trade", "gains": ["g1", "g2"]}},
    {"id": "listen", "cost": 0, "effect": {"kind": "recon", "reveals": "clue", "ahead": 2}},
    {"id": "sit", "cost": 1, "effect": {"kind": "learn", "teaches": ["c1"]}},
]


def _acting(action: str, paid: str | None = None) -> tuple[str, dict]:
    return "rest/action", {"action": action, "paid": paid}


def test_each_request_is_tallied_by_kind_with_the_items_paid_and_gained() -> None:
    tally: Counter[str] = Counter()
    before = {"rest": {"actions": [{**a, "taken": False} for a in ACTIONS]}}
    for request in (_acting("barter", "s1"), _acting("listen"), _acting("sit", "g1"),
                    ("exchange", {"member": "b", "item": None})):
        roads._tally(tally, request, before)
    assert {kind: tally[kind] for kind in ("trade", "recon", "tend", "learn", "exchange")} == \
        {"trade": 1, "recon": 1, "tend": 0, "learn": 1, "exchange": 1}
    assert (tally["items_paid"], tally["items_gained"]) == (2, 2)
