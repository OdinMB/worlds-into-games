import random

import pytest

import bot

CATALOGUE = {
    "crew": [{"id": f"m{i}"} for i in range(10)],
    "stances": [{"id": "lead"}, {"id": "offer"}, {"id": "guard"}],
    "rites": [{"id": "r1"}, {"id": "r2"}],
    "customs": [{"id": "c1"}, {"id": "c2"}, {"id": "c3"}],
}


def _run(statuses: dict[str, str], items: dict[str, str | None] | None = None) -> dict:
    items = items or {}
    return {
        "crew": [
            {"member": member, "status": status, "item": items.get(member, f"item-{member}")}
            for member, status in statuses.items()
        ]
    }


def test_the_starting_pick_is_five_distinct_from_the_roster() -> None:
    pick = bot.starting_crew(CATALOGUE, random.Random(1))
    assert len(pick) == len(set(pick)) == 5
    assert set(pick) <= {m["id"] for m in CATALOGUE["crew"]}
    assert pick == bot.starting_crew(CATALOGUE, random.Random(1))


@pytest.mark.parametrize("player", bot.PLAYERS)
@pytest.mark.parametrize("seed", range(30))
def test_every_set_out_keeps_the_games_rules(player: str, seed: int) -> None:
    run = _run({"a": "fresh", "b": "lost", "c": "wounded", "d": "weary", "e": "fresh"},
               {"e": None})
    body = bot.set_out(player, run, CATALOGUE, random.Random(seed))
    members = [f["member"] for f in body["forward"]]
    assert 1 <= len(members) <= bot.MAX_FORWARD
    assert len(set(members)) == len(members)
    assert "b" not in members  # never the lost
    assert all(f["stance"] in {"lead", "offer", "guard"} for f in body["forward"])
    assert all(not f["carries_item"] for f in body["forward"] if f["member"] == "e")
    assert body["rite"] in (None, "r1", "r2")
    assert len(body["customs"]) <= bot.MAX_CUSTOMS
    assert len(set(body["customs"])) == len(body["customs"])


def test_bold_sends_three_with_everything() -> None:
    run = _run({"a": "fresh", "b": "fresh", "c": "fresh", "d": "fresh"})
    body = bot.set_out("bold", run, CATALOGUE, random.Random(0))
    assert len(body["forward"]) == 3
    assert all(f["carries_item"] for f in body["forward"])
    assert body["rite"] is not None and len(body["customs"]) == 2


def test_cautious_sends_the_freshest_one_alone() -> None:
    run = _run({"a": "wounded", "b": "weary", "c": "fresh"})
    body = bot.set_out("cautious", run, CATALOGUE, random.Random(0))
    assert [f["member"] for f in body["forward"]] == ["c"]
    assert body["rite"] is None and body["customs"] == []


def test_the_fallback_is_the_plainest_legal_set_out() -> None:
    run = _run({"a": "lost", "b": "wounded"})
    body = bot.fallback(run, CATALOGUE)
    assert body == {"forward": [{"member": "b", "stance": "lead", "carries_item": False}],
                    "rite": None, "customs": []}


def test_mixed_draws_one_of_the_other_players() -> None:
    drawn = {bot.player_for_run("mixed", random.Random(seed)) for seed in range(50)}
    assert drawn == {"random", "bold", "cautious"}
    assert bot.player_for_run("bold", random.Random(0)) == "bold"
