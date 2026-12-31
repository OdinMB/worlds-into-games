"""The run's HTTP routes end to end, on a temp store and the rehearsal arbiter with no pause:
start a run with a picked or drawn crew, read it, an action at a resting place, an exchange, Set
out, follow the telling to its end, read a crossing again, end a run, the spend cap and a whole
road. What the player may never see is `test_api_leaks.py`; the `api` fixture is in
`conftest.py`, the rest it shares in `api_support.py`."""

import math
from collections.abc import Iterator
from dataclasses import replace
from functools import partial
from pathlib import Path
from typing import Any

import httpx
import pytest
from loguru import logger

from tests.api_support import (
    CAP,
    CONTENT,
    WORLDS,
    Api,
    events,
    hold_tellings,
    paying,
    recons,
    walkers,
)
from tests.run_support import roster_ids
from worlds_into_games.api import telling_end
from worlds_into_games.api import tellings as tellings_module
from worlds_into_games.api.rehearsal import rehearsal
from worlds_into_games.api.tellings import Tellings
from worlds_into_games.run.state import (
    UNREPORTED_CALL_USD,
    RecordedConsequence,
    RunEnd,
    RunState,
    Spend,
)
from worlds_into_games.run.store import StoreFull
from worlds_into_games.run.telling import Told, Untold


@pytest.fixture
def logged() -> Iterator[list[str]]:
    """The server's log messages while a test runs, as written."""
    messages: list[str] = []
    sink = logger.add(lambda message: messages.append(message.record["message"]), level="INFO")
    try:
        yield messages
    finally:
        logger.remove(sink)


def _ended_lines(messages: list[str], run_id: str) -> list[str]:
    return [message for message in messages if message.startswith(f"Run {run_id} ended")]


# --- starting a run ------------------------------------------------------------------------------


async def test_a_run_starts_with_the_five_picked_and_is_read_back(api: Api):
    picked = list(reversed(roster_ids()[2:7]))
    run = await api.start({"crew": picked})
    assert run["phase"] == "road"
    assert run["position"] == 0
    assert [member["member"] for member in run["crew"]] == list(roster_ids()[2:7])
    assert run["next"]["index"] == 0
    assert (await api.client.get(f"/api/runs/{run['id']}")).json() == run


async def test_a_randomized_run_starts_with_five_drawn(api: Api):
    run = await api.start({"randomize": True})
    assert len({member["member"] for member in run["crew"]}) == 5


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({}, id="neither"),
        pytest.param({"randomize": False}, id="randomize-false-alone"),
        pytest.param({"crew": list(roster_ids()[:5]), "randomize": True}, id="both"),
        pytest.param({"crew": list(roster_ids()[:4])}, id="four"),
        pytest.param({"crew": [*roster_ids()[:4], "nobody-here"]}, id="unknown"),
    ],
)
async def test_a_start_without_exactly_five_picks_or_randomize_is_refused(api: Api, body):
    response = await api.client.post("/api/runs", json=body)
    assert response.status_code == 422
    assert response.json()["problems"]


async def test_two_runs_can_be_open_at_once_and_each_reads_by_its_own_id(api: Api):
    first = await api.start()
    second = await api.start({"crew": list(roster_ids()[5:10])})
    assert first["id"] != second["id"]
    for run in (first, second):
        assert (await api.client.get(f"/api/runs/{run['id']}")).json() == run


async def test_a_start_the_store_has_no_room_for_answers_503_in_the_servers_words(
    api: Api, logged: list[str], monkeypatch: pytest.MonkeyPatch
):
    def full(state: RunState) -> None:
        raise StoreFull("no room")

    monkeypatch.setattr(api.store, "save", full)
    response = await api.client.post("/api/runs", json={"randomize": True})
    assert response.status_code == 503
    assert response.json()["detail"]
    assert any("no room" in line for line in logged)


async def test_no_route_finds_a_run_without_its_id(api: Api):
    await api.start()
    assert (await api.client.get("/api/runs/current")).status_code == 404


async def test_a_run_that_no_longer_validates_cannot_be_read_and_the_log_says_why(
    api: Api, tmp_path: Path, warned: list[str]
):
    run = await api.start()
    (tmp_path / "runs" / f"{run['id']}.json").write_text('{"id": "broken"}', encoding="utf-8")
    response = await api.client.get(f"/api/runs/{run['id']}")
    assert response.status_code == 500
    assert response.json() == {"detail": "the run cannot be read"}
    (line,) = [line for line in warned if run["id"] in line]
    assert "Traceback" in line and "Field required" in line


def _rolled_on_older_content(api: Api, run_id: str, **threshold: Any) -> None:
    """The saved run as if rolled on content of another hash, its next threshold changed."""
    state = api.store.load(run_id)
    road = list(state.road)
    road[state.position] = road[state.position].model_copy(update=threshold)
    api.store.save(state.model_copy(update={"road": tuple(road), "content_hash": "older"}))


async def test_a_run_on_older_content_whose_ids_all_resolve_reads_and_plays_on(api: Api):
    run = await api.start()
    _rolled_on_older_content(api, run["id"])
    assert (await api.client.get(f"/api/runs/{run['id']}")).json() == run
    assert (await api.set_out(run)).status_code == 202
    assert events(await api.follow(run["id"]))[-1][1] == "told"


async def test_the_catalogue_lists_the_crew_to_pick_from_each_with_the_item_they_bring(api: Api):
    catalogue = (await api.client.get("/api/content")).json()
    assert [member["id"] for member in catalogue["crew"]] == list(roster_ids())
    brought = [member.get("starting_item") for member in catalogue["crew"]]
    assert brought == [CONTENT.crew[member].starting_item for member in roster_ids()]


# --- setting out and following the telling -------------------------------------------------------


async def test_set_out_tells_the_threshold_and_the_run_moves_on(api: Api):
    run = await api.start()
    response = await api.set_out(run)
    assert response.status_code == 202
    assert response.json()["phase"] == "telling"

    told = events(await api.follow(run["id"]))
    names = [name for _, name, _ in told]
    assert names[0] == "step" and names[-1] == "told"
    assert names.count("step") == names.count("step-end") == 3
    assert "beat" in names
    assert [event_id for event_id, _, _ in told] == list(range(1, len(told) + 1))

    after = told[-1][2]["run"]
    assert after["position"] == 1
    assert after["phase"] == "road"
    assert len(after["history"]) == 1
    assert (await api.client.get(f"/api/runs/{run['id']}")).json() == after
    assert api.store.load(run["id"]).position == 1


async def test_a_reconnect_replays_after_its_last_event_and_a_read_feed_answers_204(api: Api):
    run = await api.start()
    await api.set_out(run)
    told = events(await api.follow(run["id"]))
    last = told[-1][0]
    again = events(await api.follow(run["id"], last_event_id=last - 2))
    assert again == told[-2:]
    assert (await api.follow(run["id"], last_event_id=last)).status_code == 204
    assert events(await api.follow(run["id"])) == told


async def test_the_first_beat_is_sent_while_the_episode_is_still_being_written(api: Api):
    # A rehearsal that pauses between its chunks, as a provider's stream does.
    tellings = Tellings(api.store, WORLDS, partial(rehearsal, pause_s=0.001), retry_pauses=())
    api.tell_with(tellings)
    try:
        run = await api.start()
        await api.set_out(run)
        feed = tellings.feed(run["id"])
        assert feed is not None
        published_at_first_beat: int | None = None
        async for event in feed.listen():
            if event.name == "beat" and published_at_first_beat is None:
                published_at_first_beat = feed.last_id
                assert api.store.load(run["id"]).position == 0
    finally:
        await tellings.close()
    assert published_at_first_beat is not None
    assert published_at_first_beat < feed.last_id - 5


async def test_a_telling_that_fails_after_showing_beats_is_retold_and_told_again(api: Api):
    def invents_on_the_first_attempt(encounter: Any, seed: str) -> Any:
        model = rehearsal(encounter, seed, pause_s=0)
        # Every beat of the second turn by a stranger: the episode is rejected after turn 1.
        return model.model_copy(update={"fault": "invented_id"}) if seed.endswith(":1") else model

    tellings = Tellings(api.store, WORLDS, invents_on_the_first_attempt, retry_pauses=())
    api.tell_with(tellings)
    try:
        run = await api.start()
        await api.set_out(run)
        told = events(await api.follow(run["id"]))
    finally:
        await tellings.close()
    names = [name for _, name, _ in told]
    retold = names.index("retold")
    assert told[retold][2] == {}
    assert "beat" in names[:retold]
    again = names[retold + 1 :]
    assert again[0] == "step" and again[-1] == "told"
    assert again.count("step") == again.count("step-end") == 3


async def test_set_out_is_refused_while_a_telling_runs(api: Api, monkeypatch: pytest.MonkeyPatch):
    gate = hold_tellings(monkeypatch)
    run = await api.start()
    assert (await api.set_out(run)).status_code == 202
    assert (await api.set_out(run)).status_code == 409
    assert (await api.client.get(f"/api/runs/{run['id']}")).json()["phase"] == "telling"
    gate.set()
    assert events(await api.follow(run["id"]))[-1][1] == "told"


async def test_set_out_from_a_page_behind_the_run_tells_nothing(api: Api):
    """A page that never heard its Set out was taken, or a second tab, still shows the threshold
    crossed since: its loadout must not be told, and paid for, at the next one."""
    run = await api.start()
    await api.set_out(run)
    await api.follow(run["id"])
    crossed = api.store.load(run["id"])
    assert crossed.position == 1
    assert (await api.set_out(run)).status_code == 409
    assert (await api.client.get(f"/api/runs/{run['id']}")).json()["phase"] == "road"
    assert api.store.load(run["id"]) == crossed


async def test_set_out_is_refused_once_the_run_has_ended(api: Api):
    run = await api.start()
    state = api.store.load(run["id"])
    api.store.save(state.model_copy(update={"ended": RunEnd(reason="arrived", at=7)}))
    assert (await api.set_out(run)).status_code == 409


async def test_an_invalid_loadout_is_refused_with_its_problems(api: Api):
    run = await api.start()
    body = {"forward": [{"member": "nobody-here", "stance": "lead"}]}
    response = await api.client.post(f"/api/runs/{run['id']}/set-out?position=0", json=body)
    assert response.status_code == 422
    assert any("nobody-here" in problem for problem in response.json()["problems"])


def _forward(members: list[str]) -> list[dict[str, str]]:
    return [{"member": member, "stance": "lead"} for member in members]


# Requests no client sends: an id that is not one, or a list longer than a crew. Validation
# answers them before any rule runs.
_CRAFTED: list[Any] = [
    pytest.param("", {"crew": [*roster_ids()[:4], "Halima!"]}, id="crew-not-an-id"),
    pytest.param("", {"crew": list(roster_ids()[:6])}, id="crew-of-six"),
    pytest.param("/exchange", {"member": "../halima", "item": None}, id="member-not-an-id"),
    pytest.param("/exchange", {"member": "halima", "item": "Cargo Salt"}, id="item-not-an-id"),
    pytest.param("/set-out?position=0", {"forward": _forward(["halima"] * 6)}, id="six-forward"),
    pytest.param("/set-out", {"forward": _forward(["halima"])}, id="no-position"),
    pytest.param(
        "/set-out?position=0",
        {"forward": _forward(["halima"]), "customs": ["no-whistling"] * 6},
        id="six-customs",
    ),
]


@pytest.mark.parametrize(("path", "body"), _CRAFTED)
async def test_a_crafted_request_fails_validation_before_the_rules_see_it(
    api: Api, path: str, body: dict[str, Any]
):
    run = await api.start()
    url = f"/api/runs/{run['id']}{path}" if path else "/api/runs"
    response = await api.client.post(url, json=body)
    assert response.status_code == 422
    assert "detail" in response.json() and "problems" not in response.json()


@pytest.mark.parametrize(
    ("forward", "customs", "words"),
    [
        pytest.param(4, 0, "at most 3", id="four-forward"),
        pytest.param(1, 2, "at most one", id="two-customs"),
    ],
)
async def test_a_loadout_over_a_rule_but_within_the_caps_is_the_rules_to_refuse(
    api: Api, forward: int, customs: int, words: str
):
    run = await api.start()
    body = {"forward": _forward(walkers(run)[:forward]), "customs": run["customs"][:customs]}
    response = await api.client.post(f"/api/runs/{run['id']}/set-out?position=0", json=body)
    assert response.status_code == 422
    assert any(words in problem for problem in response.json()["problems"])


_POSTED: dict[str, dict[str, Any]] = {
    "/set-out?position=0": {"forward": []},
    "/rest/action": {"action": "salt-market-gate-talk"},
    "/exchange": {"member": "halima", "item": None},
    "/end": {},
}


@pytest.mark.parametrize("path", ["", "/telling", "/history/0", *_POSTED])
async def test_a_malformed_or_unknown_run_id_is_not_found(api: Api, path: str):
    for run_id in ("..%2Fx", "not-a-run", "0" * 32):
        method = api.client.post if path in _POSTED else api.client.get
        kwargs: dict[str, Any] = {"json": _POSTED[path]} if path in _POSTED else {}
        response = await method(f"/api/runs/{run_id}{path}", **kwargs)
        assert response.status_code == 404, (run_id, path)


@pytest.mark.parametrize("path", ["", *_POSTED])
async def test_a_run_naming_content_that_is_gone_is_refused_before_anything_is_saved(
    api: Api, tmp_path: Path, logged: list[str], path: str
):
    run = await api.start()
    _rolled_on_older_content(api, run["id"], challenge="retired-challenge")
    file = tmp_path / "runs" / f"{run['id']}.json"
    before = file.read_bytes()
    url = f"/api/runs/{run['id']}{path}"
    response = await (
        api.client.post(url, json=_POSTED[path]) if path in _POSTED else api.client.get(url)
    )
    assert response.status_code == 409, response.text
    assert "content" in response.json()["detail"]
    assert file.read_bytes() == before
    assert any(run["id"] in line and "retired-challenge" in line for line in logged)


async def test_a_run_never_told_has_no_telling_to_follow(api: Api):
    run = await api.start()
    assert (await api.follow(run["id"])).status_code == 404


def _capture_outcomes(monkeypatch: pytest.MonkeyPatch) -> list[Told | Untold]:
    """Every telling's outcome, as `tell` returns it, in order."""
    outcomes: list[Told | Untold] = []
    real_tell = tellings_module.tell

    async def capturing_tell(*args: Any, **kwargs: Any) -> Told | Untold:
        outcome = await real_tell(*args, **kwargs)
        outcomes.append(outcome)
        return outcome

    monkeypatch.setattr(tellings_module, "tell", capturing_tell)
    return outcomes


def _spent(state: RunState, outcomes: list[Told | Untold]) -> RunState:
    """`state` with the spend of the one telling captured added, and nothing else changed."""
    (outcome,) = outcomes
    assert outcome.spend.calls >= 1
    return state.model_copy(update={"spend": state.spend.plus(outcome.spend)})


async def _ends_in_error(api: Api, run_id: str) -> None:
    told = events(await api.follow(run_id))
    assert told[-1][1] == "untold"
    assert told[-1][2]["failure"] == "error"


async def test_a_telling_that_breaks_before_its_outcome_ends_untold_and_leaves_the_run_as_it_was(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    async def broken(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("a bug in telling")

    monkeypatch.setattr(tellings_module, "tell", broken)
    run = await api.start()
    await api.set_out(run)
    await _ends_in_error(api, run["id"])
    assert (await api.client.get(f"/api/runs/{run['id']}")).json() == run


async def test_a_failure_while_applying_the_outcome_ends_untold_and_keeps_the_run_and_its_spend(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    def broken(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("a bug in applying the outcome")

    outcomes = _capture_outcomes(monkeypatch)
    monkeypatch.setattr(telling_end, "apply_resolution", broken)
    run = await api.start()
    saved = api.store.load(run["id"])
    await api.set_out(run)
    await _ends_in_error(api, run["id"])
    # The calls were paid for, so the run's spend, which the cap reads, counts them.
    assert api.store.load(run["id"]) == _spent(saved, outcomes)
    assert (await api.client.get(f"/api/runs/{run['id']}")).json()["phase"] == "road"


def _fail_next_saves(monkeypatch: pytest.MonkeyPatch, api: Api, times: int) -> list[OSError]:
    """The store's next `times` saves fail and later ones work; the failures still to come."""
    real_save = api.store.save
    failures = [OSError("the disk is full")] * times

    def failing_save(state: RunState) -> None:
        if failures:
            raise failures.pop()
        real_save(state)

    monkeypatch.setattr(api.store, "save", failing_save)
    return failures


async def test_a_set_out_saves_the_run_unchanged_before_its_story_is_asked_for(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    run = await api.start()
    stored = api.store.load(run["id"])
    happened: list[RunState | str] = []
    real_save = api.store.save

    def recorded_save(state: RunState) -> None:
        happened.append(state)
        real_save(state)

    async def recorded_tell(*args: Any, **kwargs: Any) -> Untold:
        happened.append("asked for")
        return Untold(attempts=1, spend=Spend(calls=1, unreported=1), failure="refusal")

    monkeypatch.setattr(api.store, "save", recorded_save)
    monkeypatch.setattr(tellings_module, "tell", recorded_tell)
    nobody = {"forward": [{"member": "nobody-here", "stance": "lead"}]}
    refused = await api.client.post(f"/api/runs/{run['id']}/set-out?position=0", json=nobody)
    assert refused.status_code == 422
    assert happened == []
    assert (await api.set_out(run)).status_code == 202
    await api.follow(run["id"])
    assert happened[:2] == [stored, "asked for"]


async def test_a_set_out_that_cannot_be_saved_asks_for_no_story_and_can_be_tried_again(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    """With a store that reads but does not write, a story would be paid for and lost, and its spend
    with it, so the cap per run would never count it."""
    outcomes = _capture_outcomes(monkeypatch)
    run = await api.start()
    stored = api.store.load(run["id"])
    failures = _fail_next_saves(monkeypatch, api, 1)
    # As the server answers it: a test's client otherwise raises what the app raised.
    transport = httpx.ASGITransport(app=api.app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        failed = await replace(api, client=client).set_out(run)
    assert not failures
    assert failed.status_code == 500
    # The client takes only JSON for the app's answer, and any other for an action not taken.
    assert "json" not in failed.headers["content-type"]
    assert not api.tellings.is_running(run["id"])
    assert (await api.follow(run["id"])).status_code == 404
    assert (await api.client.get(f"/api/runs/{run['id']}")).json() == run
    assert api.store.load(run["id"]) == stored
    assert outcomes == []

    assert (await api.set_out(run)).status_code == 202
    assert events(await api.follow(run["id"]))[-1][1] == "told"
    assert len(outcomes) == 1


async def test_a_story_told_survives_one_failed_save(api: Api, monkeypatch: pytest.MonkeyPatch):
    gate = hold_tellings(monkeypatch)
    run = await api.start()
    await api.set_out(run)
    failures = _fail_next_saves(monkeypatch, api, 1)
    gate.set()
    assert events(await api.follow(run["id"]))[-1][1] == "told"
    assert not failures
    assert api.store.load(run["id"]).position == 1


async def test_a_crossing_that_cannot_be_saved_still_records_the_calls_spend(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    outcomes = _capture_outcomes(monkeypatch)
    gate = hold_tellings(monkeypatch)
    run = await api.start()
    saved = api.store.load(run["id"])
    await api.set_out(run)
    failures = _fail_next_saves(monkeypatch, api, 2)
    gate.set()
    await _ends_in_error(api, run["id"])
    assert not failures
    assert api.store.load(run["id"]) == _spent(saved, outcomes)


async def test_a_telling_whose_run_can_be_neither_saved_nor_read_still_ends(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    """The player is shown the run as it was, and is not left waiting for the end of the story."""

    def unreadable(run_id: str) -> RunState:
        raise OSError("the disk is gone")

    gate = hold_tellings(monkeypatch)
    run = await api.start()
    await api.set_out(run)
    failures = _fail_next_saves(monkeypatch, api, 3)
    monkeypatch.setattr(api.store, "load", unreadable)
    gate.set()
    told = events(await api.follow(run["id"]))
    assert not failures
    assert told[-1][1] == "untold" and told[-1][2]["failure"] == "error"
    assert told[-1][2]["run"]["position"] == 0


async def test_a_failure_after_the_told_run_is_saved_keeps_the_crossing(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    def broken(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("a bug in the told event")

    outcomes = _capture_outcomes(monkeypatch)
    monkeypatch.setattr(telling_end, "told_event", broken)
    run = await api.start()
    saved = api.store.load(run["id"])
    await api.set_out(run)
    await _ends_in_error(api, run["id"])
    after = api.store.load(run["id"])
    assert after.position == 1
    assert after.spend == _spent(saved, outcomes).spend


# --- a resting place and exchanges ---------------------------------------------------------------


def _found(run: dict[str, Any]) -> int:
    """How many things recon has turned up on the road ahead, as the view shows them."""
    ahead = [run["next"], *run["ahead"]] if run["next"] else run["ahead"]
    return sum(len(threshold["face_up"]) + len(threshold["clues"]) for threshold in ahead)


async def test_a_rest_action_answers_with_it_taken_and_what_it_revealed(api: Api):
    run = await api.at_rest(await api.start())
    recon = recons(run)[0]
    response = await api.act(run["id"], paying(recon, run))
    assert response.status_code == 200, response.text
    after = response.json()
    taken = {action["id"]: action["taken"] for action in after["rest"]["actions"]}
    assert taken[recon["id"]] and sum(taken.values()) == 1
    assert after["rest"]["actions_left"] == run["rest"]["actions_left"] - 1
    assert _found(after) > _found(run)
    assert (await api.client.get(f"/api/runs/{run['id']}")).json() == after


async def test_a_priced_action_paid_with_a_carried_item_empties_the_payers_hand(api: Api):
    run = await api.at_rest(await api.start())
    assert run["spares"] == []
    payer = run["crew"][1]
    body = {"action": "test-trade", "paid": payer["item"], "payer": payer["member"]}
    response = await api.act(run["id"], body)
    assert response.status_code == 200, response.text
    after = response.json()
    assert after["crew"][1]["item"] is None
    # Every other member keeps what they held, the one before the payer included.
    others = [i for i in range(len(run["crew"])) if i != 1]
    assert [after["crew"][i] for i in others] == [run["crew"][i] for i in others]
    assert after["spares"] == ["palm-rope", "acacia-gum"]


async def test_a_rest_action_away_from_a_rest_answers_422_with_its_problems(api: Api):
    run = await api.start()
    response = await api.act(run["id"], {"action": "salt-market-gate-talk"})
    assert response.status_code == 422
    assert any("resting place" in problem for problem in response.json()["problems"])


async def test_an_action_the_rest_does_not_offer_answers_422_with_its_problems(api: Api):
    run = await api.at_rest(await api.start())
    response = await api.act(run["id"], {"action": "no-such-action"})
    assert response.status_code == 422
    assert any("no-such-action" in problem for problem in response.json()["problems"])


async def test_an_exchange_answers_with_the_item_put_down(api: Api):
    run = await api.start()
    holder = run["crew"][0]
    response = await api.exchange(run["id"], {"member": holder["member"], "item": None})
    assert response.status_code == 200, response.text
    after = response.json()
    assert after["crew"][0]["item"] is None
    assert after["spares"] == [*run["spares"], holder["item"]]


async def test_an_exchange_the_rules_refuse_answers_422_with_its_problems(api: Api):
    run = await api.start()
    response = await api.exchange(run["id"], {"member": "nobody-here", "item": None})
    assert response.status_code == 422
    assert any("nobody-here" in problem for problem in response.json()["problems"])


def _legal_requests(run: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """A rest action and an exchange the rules would take, as (the `Api` method, body)."""
    return [
        ("act", paying(recons(run)[0], run)),
        ("exchange", {"member": walkers(run)[0], "item": None}),
    ]


async def test_rest_actions_and_exchanges_are_refused_once_the_run_has_ended(api: Api):
    run = await api.at_rest(await api.start())
    state = api.store.load(run["id"])
    api.store.save(state.model_copy(update={"ended": RunEnd(reason="left", at=0)}))
    for route, body in _legal_requests(run):
        assert (await getattr(api, route)(run["id"], body)).status_code == 409, route


async def test_rest_actions_and_exchanges_are_refused_while_a_telling_runs(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    gate = hold_tellings(monkeypatch)
    run = await api.at_rest(await api.start())
    assert (await api.set_out(run)).status_code == 202
    for route, body in _legal_requests(run):
        assert (await getattr(api, route)(run["id"], body)).status_code == 409, route
    gate.set()
    assert events(await api.follow(run["id"]))[-1][1] == "told"


async def test_after_an_untold_telling_the_rest_takes_no_action_but_an_exchange(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    async def untold(*args: Any, **kwargs: Any) -> Untold:
        return Untold(attempts=3, spend=Spend(calls=3, unreported=3), failure="refusal")

    monkeypatch.setattr(tellings_module, "tell", untold)
    run = await api.at_rest(await api.start())
    await api.set_out(run)
    assert events(await api.follow(run["id"]))[-1][1] == "untold"
    after = (await api.client.get(f"/api/runs/{run['id']}")).json()
    assert after["rest"]["closed"]
    response = await api.act(run["id"], paying(recons(after)[0], after))
    assert response.status_code == 422
    assert any("set out" in problem for problem in response.json()["problems"])
    exchanged = await api.exchange(run["id"], {"member": walkers(after)[1], "item": None})
    assert exchanged.status_code == 200


# --- reading a crossing again --------------------------------------------------------------------


def _kept(told: list[tuple[int, str, dict[str, Any]]]) -> list[dict[str, Any]]:
    """The parts of a told telling the player keeps, those after its last `retold`, in the
    re-reading's `{name, data}` shape."""
    names = [name for _, name, _ in told]
    start = len(names) - names[::-1].index("retold") if "retold" in names else 0
    return [{"name": name, "data": data} for _, name, data in told[start:-1]]


def _aftermath(told: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in told.items() if key != "run"}


async def test_a_crossing_reads_again_as_it_was_told(api: Api):
    run = await api.start()
    await api.set_out(run)
    told = events(await api.follow(run["id"]))
    response = await api.past(run["id"], 0)
    assert response.status_code == 200, response.text
    past = response.json()
    assert past["challenge"] == run["next"]["challenge"]
    assert past["parts"] == _kept(told)
    assert past["told"] == _aftermath(told[-1][2])


async def test_a_crossing_not_made_is_not_found(api: Api):
    run = await api.start()
    assert (await api.past(run["id"], 0)).status_code == 404
    await api.set_out(run)
    events(await api.follow(run["id"]))
    assert (await api.past(run["id"], 0)).status_code == 200
    for index in (1, -1):
        assert (await api.past(run["id"], index)).status_code == 404, index


async def test_a_crossing_reads_again_while_the_next_threshold_is_told(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    run = await api.start()
    await api.set_out(run)
    after = events(await api.follow(run["id"]))[-1][2]["run"]
    first = (await api.past(run["id"], 0)).json()
    gate = hold_tellings(monkeypatch)
    assert (await api.set_out(after)).status_code == 202
    assert (await api.past(run["id"], 0)).json() == first
    gate.set()
    assert events(await api.follow(run["id"]))[-1][1] == "told"


async def test_a_consequence_the_content_no_longer_has_reads_as_none(api: Api):
    run = await api.start()
    await api.set_out(run)
    events(await api.follow(run["id"]))
    state = api.store.load(run["id"])
    gone = RecordedConsequence(turn=1, entry="no-longer-in-the-content")
    record = state.history[0].model_copy(update={"consequences": (gone,)})
    api.store.save(state.model_copy(update={"history": (record,)}))
    past = (await api.past(run["id"], 0)).json()
    ends = [part["data"] for part in past["parts"] if part["name"] == "step-end"]
    assert [end["consequence"] for end in ends] == [None, None, None]


async def test_a_crossing_whose_challenge_the_content_no_longer_has_is_not_found(api: Api):
    run = await api.start()
    await api.set_out(run)
    events(await api.follow(run["id"]))
    state = api.store.load(run["id"])
    record = state.history[0].model_copy(update={"challenge": "no-longer-in-the-content"})
    api.store.save(state.model_copy(update={"history": (record,)}))
    assert (await api.past(run["id"], 0)).status_code == 404


# --- ending a run --------------------------------------------------------------------------------


async def test_ending_an_open_run_leaves_it_where_it_stands(api: Api, logged: list[str]):
    run = await api.start()
    response = await api.end(run["id"])
    assert response.status_code == 200, response.text
    ended = response.json()
    assert ended["phase"] == "ended"
    assert ended["end"] == {"reason": "left", "at": 0}
    assert api.store.load(run["id"]).ended == RunEnd(reason="left", at=0)
    assert len(_ended_lines(logged, run["id"])) == 1
    assert "(left) after 0 threshold(s)" in _ended_lines(logged, run["id"])[0]


async def test_ending_is_refused_while_a_threshold_is_told_and_once_ended(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    gate = hold_tellings(monkeypatch)
    run = await api.start()
    assert (await api.set_out(run)).status_code == 202
    assert (await api.end(run["id"])).status_code == 409
    gate.set()
    assert events(await api.follow(run["id"]))[-1][1] == "told"
    assert api.store.load(run["id"]).ended is None
    assert (await api.end(run["id"])).status_code == 200
    assert (await api.end(run["id"])).status_code == 409


# --- the spend cap -------------------------------------------------------------------------------


async def test_set_out_is_refused_once_the_run_has_spent_its_allowance(api: Api):
    run = await api.start()
    state = api.store.load(run["id"])
    api.store.save(state.model_copy(update={"spend": Spend(calls=40, dollars=CAP)}))
    refused = await api.set_out(run)
    assert refused.status_code == 409
    # The run can go no further, so the refusal says where a new one begins.
    assert "allowance" in refused.json()["detail"] and "Settings" in refused.json()["detail"]
    api.store.save(state.model_copy(update={"spend": Spend(calls=39, dollars=CAP * 0.99)}))
    assert (await api.set_out(run)).status_code == 202
    assert events(await api.follow(run["id"]))[-1][1] == "told"


async def test_calls_that_never_reported_their_cost_use_up_the_allowance_too(api: Api):
    run = await api.start()
    state = api.store.load(run["id"])
    enough = math.ceil(CAP / UNREPORTED_CALL_USD)
    spent = Spend(calls=enough + 1, unreported=enough + 1)
    api.store.save(state.model_copy(update={"spend": spent}))
    assert (await api.set_out(run)).status_code == 409


# --- a whole road --------------------------------------------------------------------------------


async def test_a_whole_road_plays_to_its_end_and_every_crossing_reads_again(
    api: Api, logged: list[str]
):
    run = await api.start()
    road_length = run["road_length"]
    streamed: list[tuple[list[dict[str, Any]], dict[str, Any]]] = []
    for _ in range(road_length * 3):
        if run["end"] is not None:
            break
        # The first three walking members, each in the first stance, carrying what they hold.
        assert (await api.set_out(run, *walkers(run)[:3])).status_code == 202
        told = events(await api.follow(run["id"]))
        name, payload = told[-1][1], told[-1][2]
        if name == "told":
            streamed.append((_kept(told), _aftermath(payload)))
            past = (await api.past(run["id"], run["position"])).json()
            assert (past["parts"], past["told"]) == streamed[-1]
        run = payload["run"]
    assert run["end"] is not None, "the road did not end"

    history = run["history"]
    assert len(history) == len(streamed)
    end = run["end"]
    assert end["at"] == history[-1]["index"]
    if end["reason"] == "arrived":
        assert len(history) == road_length
    else:
        assert end["reason"] == "too-few-walk"
        assert len(walkers(run)) < 3
    for index, kept in enumerate(streamed):
        past = (await api.past(run["id"], index)).json()
        assert (past["parts"], past["told"]) == kept
    assert (await api.past(run["id"], len(history))).status_code == 404
    lines = _ended_lines(logged, run["id"])
    assert len(lines) == 1
    assert f"({end['reason']}) after {len(history)} threshold(s)" in lines[0]
