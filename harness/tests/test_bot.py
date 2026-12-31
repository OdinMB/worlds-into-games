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
        ],
        # The crew know these of the catalogue's rites and customs.
        "rites": ["r2"],
        "customs": ["c1", "c3"],
    }


def test_the_starting_pick_is_five_distinct_from_the_roster() -> None:
    pick = bot.starting_crew(CATALOGUE, random.Random(1))
    assert len(pick) == len(set(pick)) == 5
    assert set(pick) <= {m["id"] for m in CATALOGUE["crew"]}
    assert pick == bot.starting_crew(CATALOGUE, random.Random(1))


@pytest.mark.parametrize("player", bot.PLAYERS)
@pytest.mark.parametrize("seed", range(30))
def test_every_set_out_keeps_the_games_rules(player: str, seed: int) -> None:
    run = _run({"a": "fresh", "b": "lost", "c": "wounded", "d": "fresh", "e": "fresh"},
               {"e": None})
    body = bot.set_out(player, run, CATALOGUE, random.Random(seed))
    members = [f["member"] for f in body["forward"]]
    assert 1 <= len(members) <= bot.MAX_FORWARD
    assert len(set(members)) == len(members)
    assert "b" not in members  # never the lost
    assert all(f["stance"] in {None, "lead", "offer", "guard"} for f in body["forward"])
    assert all(not f["carries_item"] for f in body["forward"] if f["member"] == "e")
    assert body["rite"] in (None, "r2")  # only a rite the crew know
    assert len(body["customs"]) <= 1  # one custom or none, as run/threshold.py takes
    assert set(body["customs"]) <= {"c1", "c3"}  # only customs the crew know


@pytest.mark.parametrize("player", bot.PLAYERS)
@pytest.mark.parametrize("seed", range(30))
def test_no_set_out_sends_two_of_the_same_item_forward(player: str, seed: int) -> None:
    run = _run({"a": "fresh", "b": "fresh", "c": "fresh"},
               {"a": "palm-rope", "b": "palm-rope", "c": "palm-rope"})
    body = bot.set_out(player, run, CATALOGUE, random.Random(seed))
    assert sum(f["carries_item"] for f in body["forward"]) <= 1


def test_bold_carries_one_of_a_doubled_item_and_every_other() -> None:
    run = _run({"a": "fresh", "b": "fresh", "c": "fresh"}, {"a": "rope", "b": "rope"})
    body = bot.set_out("bold", run, CATALOGUE, random.Random(0))
    carried = {f["member"] for f in body["forward"] if f["carries_item"]}
    assert "c" in carried and len(carried & {"a", "b"}) == 1


def test_bold_sends_three_with_everything() -> None:
    run = _run({"a": "fresh", "b": "fresh", "c": "fresh", "d": "fresh"})
    body = bot.set_out("bold", run, CATALOGUE, random.Random(0))
    assert len(body["forward"]) == 3
    assert all(f["carries_item"] for f in body["forward"])
    assert body["rite"] == "r2" and len(body["customs"]) == 1


def test_a_crew_that_knows_no_rite_or_custom_swears_none() -> None:
    run = {**_run({"a": "fresh", "b": "fresh"}), "rites": [], "customs": []}
    for player in bot.PLAYERS:
        body = bot.set_out(player, run, CATALOGUE, random.Random(0))
        assert (body["rite"], body["customs"]) == (None, [])


def test_cautious_sends_the_freshest_one_alone() -> None:
    run = _run({"a": "wounded", "b": "lost", "c": "fresh"})
    body = bot.set_out("cautious", run, CATALOGUE, random.Random(0))
    assert [f["member"] for f in body["forward"]] == ["c"]
    assert body["rite"] is None and body["customs"] == []


def test_the_fallback_is_the_plainest_legal_set_out() -> None:
    run = _run({"a": "lost", "b": "wounded"})
    body = bot.fallback(run, CATALOGUE)
    assert body == {"forward": [{"member": "b", "stance": None, "carries_item": False}],
                    "rite": None, "customs": []}


# --- before Set out: a resting place and exchanges -----------------------------------------------


def _action(action_id: str, kind: str, cost: int = 1, **effect: object) -> dict:
    return {"id": action_id, "name": action_id, "description": "", "cost": cost, "taken": False,
            "effect": {"kind": kind, **effect}}


# A place offering every kind, the trade and the learn first, so a style's order shows.
EVERY_KIND = (
    _action("trade", "trade", gains=["g1", "g2"]),
    _action("learn", "learn", teaches=["c1", "c2", "r1"]),
    _action("recon", "recon", cost=0, reveals="clue", ahead=2),
    _action("tend-one", "tend", scope="one"),
    _action("tend-all", "tend", scope="all"),
)


def _rest_run(statuses: dict[str, str], items: dict[str, str | None] | None = None, *,
              actions: tuple[dict, ...] = EVERY_KIND, spares: tuple[str, ...] = ("s1", "s2"),
              actions_left: int = 3, closed: bool = False, rest: bool = True) -> dict:
    run = _run(statuses, items)
    for member in run["crew"]:
        member["wounds"] = [{"id": f"wound-{member['member']}"}] if member["status"] == "wounded" \
            else []
    run["spares"] = list(spares)
    run["next"] = {"face_down": [], "face_up": [], "clues": []}
    run["rest"] = {"actions": [dict(a) for a in actions], "actions_left": actions_left,
                   "closed": closed} if rest else None
    return run


def _paid_from(action: dict, body: dict, walking: dict, held: dict, spares: list) -> None:
    """The action's price taken, as run/rest.py takes it: nothing for a free action, else the
    item paid out of the spares, or out of the named payer's hand."""
    if not action["cost"]:
        assert body.get("paid") is None and body.get("payer") is None
        return
    payer = body.get("payer")
    if payer is None:
        spares.remove(body["paid"])
        return
    assert payer in walking and held[payer] == body["paid"], "not the payer's"
    held[payer] = None


def _assert_legal(run: dict, requests: list[tuple[str, dict]]) -> None:
    """Every request is one the game takes after the ones before it (run/rest.py's and
    run/exchange.py's rules)."""
    walking = {m["member"]: m for m in run["crew"] if m["status"] != "lost"}
    wounded = {member: [w["id"] for w in m["wounds"]] for member, m in walking.items()
               if m["wounds"]}
    held = {member: m["item"] for member, m in walking.items()}
    spares, known = list(run["spares"]), set(run["rites"]) | set(run["customs"])
    rest = run["rest"]
    offered = {a["id"]: a for a in rest["actions"] if not a["taken"]} if rest else {}
    left = rest["actions_left"] if rest else 0
    for route, body in requests:
        if route == "rest/action":
            assert rest is not None and not rest["closed"], "an action away from an open rest"
            assert left > 0, "a fourth action"
            left -= 1
            action = offered.pop(body["action"])  # offered, and taken once
            effect = action["effect"]
            _paid_from(action, body, walking, held, spares)
            if effect["kind"] == "trade":
                spares += effect["gains"]
            elif effect["kind"] == "tend" and effect["scope"] == "one":
                wounds = wounded.get(body["patient"], [])
                wounds.remove(body["wound"])
                if not wounds:
                    del wounded[body["patient"]]
            elif effect["kind"] == "tend":
                assert wounded, "tending all with nobody wounded"
                wounded.clear()
            elif effect["kind"] == "learn":
                assert body["learned"] in effect["teaches"] and body["learned"] not in known
                known.add(body["learned"])
            continue
        assert route == "exchange", route
        member, item = body["member"], body["item"]
        assert member in walking and held[member] != item
        if item is None or item in spares:
            if item is not None:
                spares.remove(item)
            if held[member] is not None:
                spares.append(held[member])
        else:
            holder = next(o for o in walking if held[o] == item and o != member)
            held[holder] = held[member]
        held[member] = item


REST_RUNS = {
    "plain": _rest_run({"a": "fresh", "b": "fresh", "c": "fresh", "d": "lost"}),
    "wounded": _rest_run({"a": "wounded", "b": "fresh", "c": "wounded", "d": "lost"},
                         {"b": None}),
    "no-spare": _rest_run({"a": "wounded", "b": "fresh", "c": "fresh"}, spares=()),
    "nothing-held": _rest_run({"a": "wounded", "b": "fresh", "c": "lost"},
                              {"a": None, "b": None}, spares=()),
    "one-left": _rest_run({"a": "wounded", "b": "fresh", "c": "fresh"}, actions_left=1),
    "closed": _rest_run({"a": "wounded", "b": "fresh", "c": "fresh"}, closed=True),
    "no-rest": _rest_run({"a": "fresh", "b": "fresh", "c": "fresh"}, {"a": None}, rest=False),
    "all-known": {**_rest_run({"a": "fresh", "b": "fresh"}), "rites": ["r1"],
                  "customs": ["c1", "c2"]},
    "empty-hands": _rest_run({"a": "fresh", "b": "fresh", "c": "fresh"},
                             {"a": None, "b": None}, spares=("s1", "s2", "s3")),
}


def _rest_actions(requests: list[tuple[str, dict]]) -> list[str]:
    return [body["action"] for route, body in requests if route == "rest/action"]


@pytest.mark.parametrize("player", bot.PLAYERS)
@pytest.mark.parametrize("view", REST_RUNS)
@pytest.mark.parametrize("seed", range(10))
def test_every_request_before_set_out_keeps_the_games_rules(player: str, view: str,
                                                            seed: int) -> None:
    run = REST_RUNS[view]
    _assert_legal(run, bot.prepare(player, run, random.Random(seed)))


def test_cautious_tends_then_recons_and_takes_nothing_else() -> None:
    requests = bot.prepare("cautious", REST_RUNS["wounded"], random.Random(0))
    assert _rest_actions(requests) == ["tend-one", "tend-all", "recon"]
    assert _rest_actions(bot.prepare("cautious", REST_RUNS["plain"], random.Random(0))) == \
        ["recon"]


def test_bold_recons_then_learns_then_trades() -> None:
    assert _rest_actions(bot.prepare("bold", REST_RUNS["plain"], random.Random(0))) == \
        ["recon", "learn", "trade"]


def _payments(requests: list[tuple[str, dict]]) -> list[tuple[str, str | None]]:
    """Each priced action's item paid and its payer (None: a spare)."""
    return [(body["paid"], body.get("payer")) for route, body in requests
            if route == "rest/action" and body.get("paid")]


def test_a_spare_pays_first() -> None:
    requests = bot.prepare("bold", REST_RUNS["plain"], random.Random(0))
    assert _payments(requests) == [("s1", None), ("s2", None)]


def test_with_no_spare_a_priced_action_pays_with_the_first_walkers_carried_item() -> None:
    run = _rest_run({"a": "lost", "b": "fresh", "c": "fresh"}, spares=())
    requests = bot.prepare("bold", run, random.Random(0))
    # The lost member's item is out of reach. Each payer's hand empties in the plan, so the trade
    # after the learn falls to the next carrier, and both empty hands then take its gains.
    assert _payments(requests) == [("item-b", "b"), ("item-c", "c")]
    exchanges = [(body["member"], body["item"]) for route, body in requests if route == "exchange"]
    assert exchanges == [("b", "g1"), ("c", "g2")]


def test_a_priced_action_is_skipped_when_nobody_walking_holds_anything() -> None:
    for player in ("bold", "cautious"):
        assert _rest_actions(bot.prepare(player, REST_RUNS["nothing-held"],
                                         random.Random(0))) == ["recon"]


def test_a_tend_names_a_wounded_walker_and_their_wound() -> None:
    requests = bot.prepare("cautious", REST_RUNS["wounded"], random.Random(0))
    tends = [body for route, body in requests if body.get("action") == "tend-one"]
    assert [(tend["patient"], tend["wound"]) for tend in tends] == [("a", "wound-a")]


def test_a_learn_names_a_piece_the_crew_do_not_know() -> None:
    requests = bot.prepare("bold", REST_RUNS["plain"], random.Random(0))
    learns = [body for route, body in requests if body.get("action") == "learn"]
    assert [learn["learned"] for learn in learns] == ["c2"]
    assert "learn" not in _rest_actions(bot.prepare("bold", REST_RUNS["all-known"],
                                                    random.Random(0)))


def test_no_action_is_taken_at_a_closed_rest_or_away_from_one() -> None:
    for player in bot.PLAYERS:
        for view in ("closed", "no-rest"):
            for seed in range(10):
                assert _rest_actions(bot.prepare(player, REST_RUNS[view],
                                                 random.Random(seed))) == []


def test_random_takes_any_offered_action_and_never_more_than_are_left() -> None:
    taken = [_rest_actions(bot.prepare("random", REST_RUNS["wounded"], random.Random(seed)))
             for seed in range(60)]
    assert {action for actions in taken for action in actions} == \
        {a["id"] for a in EVERY_KIND}
    assert max(len(actions) for actions in taken) == 3
    assert all(len(actions) <= 1 for actions in (
        _rest_actions(bot.prepare("random", REST_RUNS["one-left"], random.Random(seed)))
        for seed in range(20)))


def test_bold_fills_empty_hands_with_the_spares_left() -> None:
    run = {**REST_RUNS["empty-hands"], "rest": None}
    requests = bot.prepare("bold", run, random.Random(0))
    assert {body["member"] for route, body in requests if route == "exchange"} == {"a", "b"}


def test_mixed_draws_one_of_the_other_players() -> None:
    drawn = {bot.player_for_run("mixed", random.Random(seed)) for seed in range(50)}
    assert drawn == {"random", "bold", "cautious"}
    assert bot.player_for_run("bold", random.Random(0)) == "bold"
