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
    assert len(body["customs"]) <= 1  # one custom or none, as run/threshold.py takes
    assert set(body["customs"]) <= {"c1", "c2", "c3"}


def test_bold_sends_three_with_everything() -> None:
    run = _run({"a": "fresh", "b": "fresh", "c": "fresh", "d": "fresh"})
    body = bot.set_out("bold", run, CATALOGUE, random.Random(0))
    assert len(body["forward"]) == 3
    assert all(f["carries_item"] for f in body["forward"])
    assert body["rite"] is not None and len(body["customs"]) == 1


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


def _night_run(statuses: dict[str, str], items: dict[str, str | None] | None = None, *,
               jobs_left: int = 2, spares: tuple[str, ...] = ("s1",), waivers_left: int = 0,
               face_down: tuple[str, ...] = ("asks", "forbids", "third"),
               asked: str | None = None) -> dict:
    run = _run(statuses, items)
    for member in run["crew"]:
        member["wounds"] = [{"id": f"wound-{member['member']}"}] if member["status"] == "wounded" \
            else []
    run["spares"] = list(spares)
    run["next"] = {"face_down": [{"slot": slot, "label": slot} for slot in face_down],
                   "face_up": [], "clues": []}
    run["night"] = {"jobs_left": jobs_left, "slots": 2, "waivers_left": waivers_left,
                    "asked": asked, "jobs": []}
    return run


def _assert_legal(run: dict, requests: list[tuple[str, dict]]) -> None:
    """Every request is one the game takes after the ones before it (run/night.py's rules)."""
    walking = {m["member"]: m for m in run["crew"] if m["status"] != "lost"}
    wounded = {member: [w["id"] for w in m["wounds"]] for member, m in walking.items()
               if m["wounds"]}
    held = {member: m["item"] for member, m in walking.items()}
    slots, waivers = run["night"]["jobs_left"], run["night"]["waivers_left"]
    face_down = {part["slot"] for part in run["next"]["face_down"]}
    spares, busy, asked = list(run["spares"]), set(), run["night"]["asked"]
    for action, body in requests:
        member = body["member"]
        assert member in walking, (action, body)
        if action == "ask":
            assert asked is None and face_down
            asked = member
        elif action == "job":
            assert slots > 0, "a job with no slot left"
            assert member not in busy
            slots -= 1
            busy.add(member)
            if body["kind"] == "scout":
                assert member not in wounded, "the wounded only tend themselves"
                assert body["part"] in face_down
                face_down.remove(body["part"])
            else:
                patient = body["patient"]
                assert body["wound"] in wounded.get(patient, [])
                assert member not in wounded or patient == member, "the wounded tend themselves"
                if waivers:
                    assert body["item"] is None
                    waivers -= 1
                else:
                    spares.remove(body["item"])
                del wounded[patient]
        else:
            item = body["item"]
            assert held[member] != item
            if item is None or item in spares:
                if item is not None:
                    spares.remove(item)
                if held[member] is not None:
                    spares.append(held[member])
            else:
                holder = next(o for o in walking if held[o] == item and o != member)
                held[holder] = held[member]
            held[member] = item


NIGHT_RUNS = {
    "plain": _night_run({"a": "fresh", "b": "fresh", "c": "weary", "d": "lost"}),
    "wounded": _night_run({"a": "wounded", "b": "fresh", "c": "wounded", "d": "fresh"},
                          {"b": None}, spares=("s1", "s2")),
    "waiver": _night_run({"a": "wounded", "b": "fresh", "c": "fresh"}, waivers_left=1,
                         spares=()),
    "no-slot": _night_run({"a": "wounded", "b": "fresh", "c": "fresh"}, jobs_left=0),
    "all-up": _night_run({"a": "fresh", "b": "fresh", "c": "fresh"}, face_down=()),
    "empty-hands": _night_run({"a": "fresh", "b": "fresh", "c": "fresh"},
                              {"a": None, "b": None}, spares=("s1", "s2", "s3")),
}


@pytest.mark.parametrize("player", bot.PLAYERS)
@pytest.mark.parametrize("view", NIGHT_RUNS)
@pytest.mark.parametrize("seed", range(10))
def test_every_night_request_keeps_the_games_rules(player: str, view: str, seed: int) -> None:
    run = NIGHT_RUNS[view]
    _assert_legal(run, bot.night(player, run, CATALOGUE, random.Random(seed)))


def test_every_player_asks_one_walker_while_a_part_is_face_down() -> None:
    for player in bot.PLAYERS:
        asks = [r for r in bot.night(player, NIGHT_RUNS["plain"], CATALOGUE, random.Random(0))
                if r[0] == "ask"]
        assert len(asks) == 1
        assert not [r for r in bot.night(player, NIGHT_RUNS["all-up"], CATALOGUE,
                                         random.Random(0)) if r[0] == "ask"]


def test_bold_scouts_while_slots_are_left_and_fills_empty_hands() -> None:
    requests = bot.night("bold", NIGHT_RUNS["empty-hands"], CATALOGUE, random.Random(0))
    assert [body["kind"] for action, body in requests if action == "job"] == ["scout", "scout"]
    assert {body["member"] for action, body in requests if action == "exchange"} == {"a", "b"}


def test_cautious_tends_first_and_keeps_the_freshest_off_the_watch() -> None:
    requests = bot.night("cautious", NIGHT_RUNS["wounded"], CATALOGUE, random.Random(0))
    jobs = [body for action, body in requests if action == "job"]
    assert jobs[0]["kind"] == "tend"
    assert "b" not in {job["member"] for job in jobs}


def test_mixed_draws_one_of_the_other_players() -> None:
    drawn = {bot.player_for_run("mixed", random.Random(seed)) for seed in range(50)}
    assert drawn == {"random", "bold", "cautious"}
    assert bot.player_for_run("bold", random.Random(0)) == "bold"
