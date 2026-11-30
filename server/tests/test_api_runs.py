"""The run's HTTP routes end to end, on a temp store and the rehearsal arbiter with no pause:
start a run with a picked or drawn crew, read it, an action at a resting place, an exchange, Set
out, follow the telling to its end, read a crossing again, end a run, the spend cap, a whole
road, and what the player may never see of the road ahead."""

import asyncio
import json
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from typing import Any

import httpx
import pytest
from loguru import logger

from narrative_rogue.api import tellings as tellings_module
from narrative_rogue.api.app import app
from narrative_rogue.api.runs import (
    get_content,
    get_seed,
    get_spend_cap,
    get_store,
    get_tellings,
)
from narrative_rogue.api.stand_ins import rehearsal
from narrative_rogue.api.tellings import Tellings
from narrative_rogue.content.models import (
    SLOT_NAMES,
    LearnEffect,
    Picture,
    ReconEffect,
    RestAction,
    RestEffect,
    RestingPlace,
    TradeEffect,
)
from narrative_rogue.run.roll import new_run
from narrative_rogue.run.state import RecordedConsequence, RestStop, RunEnd, RunState, Spend
from narrative_rogue.run.store import RunStore
from narrative_rogue.run.telling import Told, Untold
from tests.run_support import five, roster_ids, shipped_content


def _action(action_id: str, effect: RestEffect, cost: int) -> RestAction:
    fields = {"name": f"Name of {action_id}", "description": f"About {action_id}.", "cost": cost}
    return RestAction.model_validate({"id": action_id, **fields, "effect": effect})


# One of the shipped places re-described, so the tests do not hang on the draft places: it turns
# a part face-up and hears a clue on each threshold within reach, both reaching past the next.
LOOKOUT = RestingPlace(
    id="kept-well",
    name="The Test Lookout",
    description="A lookout for tests.",
    picture=Picture(id="place.kept-well", description="A lookout for tests."),
    actions=(
        _action("test-part", ReconEffect(reveals="part", ahead=2), cost=0),
        _action("test-clue", ReconEffect(reveals="clue", ahead=3), cost=1),
        _action("test-trade", TradeEffect(gains=("palm-rope", "acacia-gum")), cost=1),
        _action("test-learn", LearnEffect(teaches=("silent-hour", "no-true-names")), cost=1),
    ),
)
CONTENT = shipped_content().with_replaced([LOOKOUT])
# The spend cap per run the tests' app answers with.
CAP = 0.10


def _suits_the_leak_test(seed: int) -> bool:
    road = new_run(CONTENT, seed=seed, crew=five()).road
    return all(threshold.rumours for threshold in road[:2]) and road[3].rest == LOOKOUT.id


# A seed whose first two thresholds each have a rumour heard, so the leak test sees one before
# and one after the first crossing, and whose resting place before threshold 3 is the lookout,
# so it sees a part and a clue of a later threshold revealed.
SEED = next(seed for seed in range(1000) if _suits_the_leak_test(seed))


@dataclass
class Api:
    client: httpx.AsyncClient
    store: RunStore
    tellings: Tellings

    async def start(self, body: dict[str, Any] | None = None) -> dict[str, Any]:
        response = await self.client.post("/api/runs", json=body or {"crew": list(five())})
        assert response.status_code == 201, response.text
        return response.json()

    async def set_out(self, run: dict[str, Any], *members: str) -> httpx.Response:
        held = {member["member"]: member["item"] for member in run["crew"]}
        chosen = members or (run["crew"][0]["member"],)
        body = {
            "forward": [
                {"member": member, "stance": "lead", "carries_item": held[member] is not None}
                for member in chosen
            ]
        }
        return await self.client.post(f"/api/runs/{run['id']}/set-out", json=body)

    async def follow(self, run_id: str, last_event_id: int | None = None) -> httpx.Response:
        headers = {"Last-Event-ID": str(last_event_id)} if last_event_id is not None else {}
        return await self.client.get(f"/api/runs/{run_id}/telling", headers=headers)

    async def act(self, run_id: str, body: dict[str, Any]) -> httpx.Response:
        return await self.client.post(f"/api/runs/{run_id}/rest/action", json=body)

    async def exchange(self, run_id: str, body: dict[str, Any]) -> httpx.Response:
        return await self.client.post(f"/api/runs/{run_id}/exchange", json=body)

    async def at_rest(self, run: dict[str, Any]) -> dict[str, Any]:
        """The run standing at the resting place the road holds before its threshold 3, with
        nothing taken, as read back."""
        state = self.store.load(run["id"])
        place = state.road[3].rest
        assert place is not None
        self.store.save(state.model_copy(update={"rest": RestStop(place=place)}))
        at_rest = (await self.client.get(f"/api/runs/{run['id']}")).json()
        assert at_rest["rest"] is not None, "the view does not show the resting place"
        return at_rest

    async def past(self, run_id: str, index: int | str) -> httpx.Response:
        return await self.client.get(f"/api/runs/{run_id}/history/{index}")

    async def end(self, run_id: str) -> httpx.Response:
        return await self.client.post(f"/api/runs/{run_id}/end")


@pytest.fixture
async def api(tmp_path: Path) -> AsyncIterator[Api]:
    store = RunStore(tmp_path / "runs", content_hash=CONTENT.content_hash())
    tellings = Tellings(store, CONTENT, partial(rehearsal, pause_s=0), retry_pauses=())
    app.dependency_overrides[get_content] = lambda: CONTENT
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_tellings] = lambda: tellings
    app.dependency_overrides[get_seed] = lambda: SEED
    app.dependency_overrides[get_spend_cap] = lambda: CAP
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            yield Api(client, store, tellings)
    finally:
        await tellings.close()
        app.dependency_overrides.clear()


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


def _hold_tellings(monkeypatch: pytest.MonkeyPatch) -> asyncio.Event:
    """Holds every telling before its first call until the returned event is set."""
    gate = asyncio.Event()
    real_tell = tellings_module.tell

    async def held_tell(*args: Any, **kwargs: Any) -> Any:
        await gate.wait()
        return await real_tell(*args, **kwargs)

    monkeypatch.setattr(tellings_module, "tell", held_tell)
    return gate


def events(response: httpx.Response) -> list[tuple[int, str, dict[str, Any]]]:
    """The server-sent events in a response body: id, name and payload."""
    parsed = []
    for block in response.text.strip().split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.split("\n"))
        parsed.append((int(fields["id"]), fields["event"], json.loads(fields["data"])))
    return parsed


# --- starting a run ------------------------------------------------------------------------------


async def test_a_run_starts_with_the_five_picked_and_is_read_back(api: Api):
    picked = list(reversed(roster_ids()[2:7]))
    run = await api.start({"crew": picked})
    assert run["phase"] == "road"
    assert run["position"] == 0
    assert [member["member"] for member in run["crew"]] == list(roster_ids()[2:7])
    assert run["next"]["index"] == 0
    assert (await api.client.get(f"/api/runs/{run['id']}")).json() == run
    assert (await api.client.get("/api/runs/current")).json() == run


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


async def _no_current_run(api: Api) -> None:
    """No run is open: a normal state, so 200 with null, never a 4xx a browser logs."""
    response = await api.client.get("/api/runs/current")
    assert response.status_code == 200, response.text
    assert response.json() is None


async def test_no_current_run_before_one_starts(api: Api):
    await _no_current_run(api)


async def test_no_current_run_when_every_saved_run_fails_to_validate(api: Api, tmp_path: Path):
    run = await api.start()
    (tmp_path / "runs" / f"{run['id']}.json").write_text('{"id": "broken"}', encoding="utf-8")
    await _no_current_run(api)


async def test_a_second_run_cannot_start_while_one_is_open(api: Api):
    await api.start()
    response = await api.client.post("/api/runs", json={"randomize": True})
    assert response.status_code == 409


def _rolled_on_older_content(api: Api, run_id: str, **threshold: Any) -> None:
    """The saved run as if rolled on content of another hash, its next threshold changed."""
    state = api.store.load(run_id)
    road = list(state.road)
    road[state.position] = road[state.position].model_copy(update=threshold)
    api.store.save(state.model_copy(update={"road": tuple(road), "content_hash": "older"}))


async def test_an_open_run_naming_content_that_is_gone_is_not_offered(
    api: Api, logged: list[str]
):
    run = await api.start()
    _rolled_on_older_content(api, run["id"], challenge="retired-challenge")
    await _no_current_run(api)
    assert any(run["id"] in line and "retired-challenge" in line for line in logged)
    assert (await api.start())["id"] != run["id"]


async def test_an_open_run_on_older_content_whose_ids_all_resolve_plays_on(api: Api):
    run = await api.start()
    _rolled_on_older_content(api, run["id"])
    assert (await api.client.get("/api/runs/current")).json() == run
    assert (await api.client.post("/api/runs", json={"randomize": True})).status_code == 409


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
    tellings = Tellings(api.store, CONTENT, partial(rehearsal, pause_s=0.001), retry_pauses=())
    app.dependency_overrides[get_tellings] = lambda: tellings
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

    tellings = Tellings(api.store, CONTENT, invents_on_the_first_attempt, retry_pauses=())
    app.dependency_overrides[get_tellings] = lambda: tellings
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
    gate = _hold_tellings(monkeypatch)
    run = await api.start()
    assert (await api.set_out(run)).status_code == 202
    assert (await api.set_out(run)).status_code == 409
    assert (await api.client.get(f"/api/runs/{run['id']}")).json()["phase"] == "telling"
    gate.set()
    assert events(await api.follow(run["id"]))[-1][1] == "told"


async def test_set_out_is_refused_once_the_run_has_ended(api: Api):
    run = await api.start()
    state = api.store.load(run["id"])
    api.store.save(state.model_copy(update={"ended": RunEnd(reason="arrived", at=7)}))
    assert (await api.set_out(run)).status_code == 409


async def test_an_invalid_loadout_is_refused_with_its_problems(api: Api):
    run = await api.start()
    body = {"forward": [{"member": "nobody-here", "stance": "lead"}]}
    response = await api.client.post(f"/api/runs/{run['id']}/set-out", json=body)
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
    pytest.param("/set-out", {"forward": _forward(["halima"] * 6)}, id="six-forward"),
    pytest.param(
        "/set-out",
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
    body = {"forward": _forward(_walkers(run)[:forward]), "customs": run["customs"][:customs]}
    response = await api.client.post(f"/api/runs/{run['id']}/set-out", json=body)
    assert response.status_code == 422
    assert any(words in problem for problem in response.json()["problems"])


_POSTED: dict[str, dict[str, Any]] = {
    "/set-out": {"forward": []},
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


async def test_a_failure_while_applying_the_outcome_ends_untold_and_keeps_the_run_and_its_spend(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    def broken(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("a bug in applying the outcome")

    outcomes = _capture_outcomes(monkeypatch)
    monkeypatch.setattr(tellings_module, "apply_resolution", broken)
    run = await api.start()
    saved = api.store.load(run["id"])
    await api.set_out(run)
    await _ends_in_error(api, run["id"])
    # The calls were paid for, so the run's spend, which the cap reads, counts them.
    assert api.store.load(run["id"]) == _spent(saved, outcomes)
    assert (await api.client.get(f"/api/runs/{run['id']}")).json()["phase"] == "road"


async def test_a_save_that_fails_after_the_call_still_records_the_calls_spend(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    outcomes = _capture_outcomes(monkeypatch)
    run = await api.start()
    saved = api.store.load(run["id"])
    real_save = api.store.save
    failures = [OSError("the disk is full")]

    def save_failing_once(state: RunState) -> None:
        if failures:
            raise failures.pop()
        real_save(state)

    monkeypatch.setattr(api.store, "save", save_failing_once)
    await api.set_out(run)
    await _ends_in_error(api, run["id"])
    assert not failures
    assert api.store.load(run["id"]) == _spent(saved, outcomes)


async def test_a_failure_after_the_told_run_is_saved_keeps_the_crossing(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    def broken(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("a bug in the told event")

    outcomes = _capture_outcomes(monkeypatch)
    monkeypatch.setattr(tellings_module, "told_event", broken)
    run = await api.start()
    saved = api.store.load(run["id"])
    await api.set_out(run)
    await _ends_in_error(api, run["id"])
    after = api.store.load(run["id"])
    assert after.position == 1
    assert after.spend == _spent(saved, outcomes).spend


# --- a resting place and exchanges ---------------------------------------------------------------


def _walkers(run: dict[str, Any]) -> list[str]:
    return [member["member"] for member in run["crew"] if member["status"] != "lost"]


def _found(run: dict[str, Any]) -> int:
    """How many things recon has turned up on the road ahead, as the view shows them."""
    ahead = [run["next"], *run["ahead"]] if run["next"] else run["ahead"]
    return sum(len(threshold["face_up"]) + len(threshold["clues"]) for threshold in ahead)


def _recons(run: dict[str, Any]) -> list[dict[str, Any]]:
    """The recon actions of the resting place the run stands at, the farthest-reaching first."""
    recons = [a for a in run["rest"]["actions"] if a["effect"]["kind"] == "recon"]
    return sorted(recons, key=lambda action: -action["effect"]["ahead"])


def _carrier(run: dict[str, Any]) -> dict[str, Any] | None:
    """The first walking member, in crew order, who carries an item."""
    return next((m for m in run["crew"] if m["status"] != "lost" and m["item"]), None)


def _paying(action: dict[str, Any], run: dict[str, Any]) -> dict[str, Any]:
    """The body that takes `action`, paid when it costs an item with what the first walker who
    carries one holds, naming them as the payer (a run starts with no spares: ADR-0037)."""
    if not action["cost"]:
        return {"action": action["id"]}
    payer = _carrier(run)
    assert payer is not None, "nobody walking carries an item to pay with"
    return {"action": action["id"], "paid": payer["item"], "payer": payer["member"]}


async def test_a_rest_action_answers_with_it_taken_and_what_it_revealed(api: Api):
    run = await api.at_rest(await api.start())
    recon = _recons(run)[0]
    response = await api.act(run["id"], _paying(recon, run))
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
    assert [member["item"] for member in after["crew"]][2:] == [
        member["item"] for member in run["crew"]
    ][2:]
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
        ("act", _paying(_recons(run)[0], run)),
        ("exchange", {"member": _walkers(run)[0], "item": None}),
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
    gate = _hold_tellings(monkeypatch)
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
    response = await api.act(run["id"], _paying(_recons(after)[0], after))
    assert response.status_code == 422
    assert any("set out" in problem for problem in response.json()["problems"])
    exchanged = await api.exchange(run["id"], {"member": _walkers(after)[1], "item": None})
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
    gate = _hold_tellings(monkeypatch)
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


async def test_ending_an_open_run_leaves_it_and_a_new_run_can_begin(api: Api, logged: list[str]):
    run = await api.start()
    response = await api.end(run["id"])
    assert response.status_code == 200, response.text
    ended = response.json()
    assert ended["phase"] == "ended"
    assert ended["end"] == {"reason": "left", "at": 0}
    assert api.store.load(run["id"]).ended == RunEnd(reason="left", at=0)
    assert len(_ended_lines(logged, run["id"])) == 1
    assert "(left) after 0 threshold(s)" in _ended_lines(logged, run["id"])[0]
    await _no_current_run(api)
    assert (await api.client.post("/api/runs", json={"randomize": True})).status_code == 201


async def test_ending_is_refused_while_a_threshold_is_told_and_once_ended(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    gate = _hold_tellings(monkeypatch)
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
    assert "allowance" in refused.json()["detail"]
    api.store.save(state.model_copy(update={"spend": Spend(calls=39, dollars=CAP * 0.99)}))
    assert (await api.set_out(run)).status_code == 202
    assert events(await api.follow(run["id"]))[-1][1] == "told"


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
        assert (await api.set_out(run, *_walkers(run)[:3])).status_code == 202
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
        assert len(_walkers(run)) < 3
    for index, kept in enumerate(streamed):
        past = (await api.past(run["id"], index)).json()
        assert (past["parts"], past["told"]) == kept
    assert (await api.past(run["id"], len(history))).status_code == 404
    lines = _ended_lines(logged, run["id"])
    assert len(lines) == 1
    assert f"({end['reason']}) after {len(history)} threshold(s)" in lines[0]


# --- what the player may never see ---------------------------------------------------------------


def _texts(value: object) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, inner in value.items():
            yield key
            yield from _texts(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from _texts(inner)


def _secrets_of(challenge_ids: list[str], held_wounds: set[str]) -> set[str]:
    """What must stay hidden while these challenges are not crossed: every variant's id, facts
    and why, every clue's id and wording, every consequence's `when`, every hook, every rumour's
    pointer; and every wound card nobody holds. What the crew know (`_known`) is taken out by the
    caller."""
    hidden: set[str] = set()
    for challenge_id in challenge_ids:
        challenge = CONTENT.challenges[challenge_id]
        for entry in challenge.consequences:
            hidden.add(entry.when)
        for slot in SLOT_NAMES:
            for variant in getattr(challenge, slot).variants:
                hidden |= {variant.id, variant.facts, variant.why}
                hidden |= {clue.id for clue in variant.clues}
                hidden |= {clue.wording for clue in variant.clues}
                hidden |= {entry.when for entry in variant.consequences}
        hidden |= {hook.id for hook in challenge.hooks} | {hook.line for hook in challenge.hooks}
    for card in CONTENT.wound_cards.values():
        if card.id not in held_wounds:
            hidden |= {card.id, card.cost}
    return hidden


def _known(state: RunState) -> set[str]:
    """What the crew know of the thresholds not yet crossed: the facts of each part recon turned
    face-up and the wording of each clue it heard."""
    facts = {
        CONTENT.variants[state.road[face.threshold].rolled.of(face.part)].facts
        for face in state.face_up
        if face.threshold >= state.position
    }
    return facts | {
        CONTENT.clues[known.clue].wording
        for known in state.clues
        if known.threshold >= state.position
    }


def _beyond_reach(state: RunState) -> set[str]:
    """What must stay hidden of the road past the threshold ahead: every later threshold's
    opening, signs, stakes and passage for the wait (only its challenge's id, name and picture go
    out, once recon reached it), the challenge's id, name and picture of each one recon did not
    reach, and everything of each resting place the crew have not reached."""
    reached = {face.threshold for face in state.face_up} | {c.threshold for c in state.clues}
    hidden: set[str] = set()
    for index in range(state.position + 1, len(state.road)):
        challenge = CONTENT.challenges[state.road[index].challenge]
        hidden |= {challenge.opening, challenge.stakes, challenge.wait_passage, *challenge.signs}
        if index not in reached:
            hidden |= {challenge.id, challenge.name, challenge.picture.id}
    visited = {record.rest.place for record in state.history if record.rest is not None}
    if state.rest is not None:
        visited.add(state.rest.place)
    for place in CONTENT.resting_places.values():
        if place.id not in visited:
            hidden |= {place.name, place.description, place.picture.id}
            hidden |= {text for action in place.actions for text in (action.id, action.name)}
    return hidden


def _hidden(state: RunState, run: dict[str, Any]) -> set[str]:
    """Everything the player may not see as the run stands: what each threshold not yet crossed
    hides, less what recon revealed of it, and what lies beyond recon's reach."""
    road = [threshold.challenge for threshold in state.road[state.position :]]
    return (_secrets_of(road, _held_wounds(run)) - _known(state)) | _beyond_reach(state)


def _kept_once_told(state: RunState, crossing: int) -> set[str]:
    """What the crossing at `crossing` in the history keeps on the server once told (ADR-0021):
    each rolled variant's `why` and its facts, less a part recon turned face-up, which the crew
    knew before they crossed; the hook its encounter drew; and the arbiter's deciding lines."""
    record = state.history[crossing]
    rolled = state.road[record.index].rolled
    known = {face.part for face in state.face_up_at(record.index)}
    kept: set[str] = set(record.episode.judgement.deciding)
    for slot in SLOT_NAMES:
        variant = CONTENT.variants[rolled.of(slot)]
        kept |= {variant.why} if slot in known else {variant.why, variant.facts}
    if record.hook is not None:
        kept.add(CONTENT.hooks[record.hook].line)
    return kept


def _held_wounds(run: dict[str, Any]) -> set[str]:
    """The wound cards the crew hold, a tended one (whose scar a member carries) included."""
    scars = {scar["id"] for member in run["crew"] for scar in member["scars"]}
    held = {wound["id"] for member in run["crew"] for wound in member["wounds"]}
    return held | {card.id for card in CONTENT.wound_cards.values() if card.scar.id in scars}


def _leaks(documents: list[object], hidden: set[str]) -> list[str]:
    texts = [text for document in documents for text in _texts(document)]
    return sorted(secret for secret in hidden if any(secret in text for text in texts))


async def _take_every_recon(api: Api, run: dict[str, Any]) -> list[dict[str, Any]]:
    """Every run view answered while the run takes each recon its resting place offers, the
    farthest-reaching first, as many as the visit allows, a priced one paid with a walker's
    carried item (`_paying`). A recon that costs an item when nobody walking carries one, or with
    nothing left to reveal, is skipped."""
    answered: list[dict[str, Any]] = []
    for recon in _recons(run)[: run["rest"]["actions_left"]]:
        if recon["cost"] and _carrier(run) is None:
            continue
        response = await api.act(run["id"], _paying(recon, run))
        if response.status_code == 422:
            continue
        assert response.status_code == 200, response.text
        run = response.json()
        answered.append(run)
    return answered


async def test_no_view_or_event_shows_what_the_road_ahead_hides(api: Api):
    """Plays the shipped content to the resting place before threshold 3, the lookout, takes
    every recon it offers, and crosses that threshold. Before each Set out and after each
    telling, no view or event holds what a threshold not yet crossed hides beyond what recon
    revealed, nothing of a later threshold recon did not reach, and nothing of a resting place
    not reached."""
    catalogue = (await api.client.get("/api/content")).json()
    run = await api.start()
    while run["end"] is None and run["position"] <= 3:
        before: list[object] = [catalogue, run]
        assert (run["rest"] is not None) == (run["position"] == 3), run["position"]
        if run["rest"] is not None:
            before += await _take_every_recon(api, run)
            run = before[-1]
            assert isinstance(run, dict)
            later = run["ahead"]
            assert any(entry["face_up"] for entry in later), "no later part was turned face-up"
            assert any(entry["clues"] for entry in later), "no clue of a later threshold was heard"
        state = api.store.load(run["id"])
        before.append((await api.set_out(run, *_walkers(run)[:3])).json())
        assert _leaks(before, _hidden(state, run)) == [], f"before threshold {state.position}"

        told = events(await api.follow(run["id"]))
        assert told[-1][1] == "told"
        run = told[-1][2]["run"]
        past = (await api.past(run["id"], run["position"] - 1)).json()
        after = [*(payload for _, _, payload in told), past]
        state = api.store.load(run["id"])
        assert _leaks(after, _hidden(state, run)) == [], f"after threshold {state.position - 1}"
        # Nor what the threshold just crossed keeps on the server once told.
        assert _leaks(after, _kept_once_told(state, -1)) == [], f"told {state.position - 1}"

    assert run["position"] == 4, "the road did not reach past its first resting place"
    visit = run["history"][3]["rest"]
    assert visit is not None, "the History does not keep the visit"
    recons = [line for line in visit["taken"] if line["kind"] == "recon"]
    # The History's recon lines carry a part and a clue of a threshold past the one crossed, still
    # ahead when the check after it read them.
    for finds in ("face_up", "clues"):
        indices = [find["index"] for line in recons for find in line[finds]]
        assert any(index >= run["position"] for index in indices), finds


async def test_a_crossed_threshold_keeps_its_parts_hook_and_deciding_lines_on_the_server(api: Api):
    """Neither the `told` event nor the crossing read again carries a reveal: the threshold's
    rolled parts' facts and why, the hook its encounter drew and the arbiter's deciding lines stay
    on the server, as the owner decided on 2026-11-29 (ADR-0021)."""
    run = await api.start()
    assert (await api.set_out(run, *_walkers(run)[:3])).status_code == 202
    told = events(await api.follow(run["id"]))
    assert told[-1][1] == "told"
    past = (await api.past(run["id"], 0)).json()
    state = api.store.load(run["id"])
    record = state.history[0]
    rolled = [CONTENT.variants[state.road[0].rolled.of(slot)] for slot in SLOT_NAMES]
    # The crossing holds every kind of secret the check looks for, none of it known beforehand,
    # so the check cannot pass for want of one.
    assert all(variant.facts and variant.why for variant in rolled)
    assert state.face_up_at(0) == ()
    assert record.hook is not None and record.episode.judgement.deciding

    assert "reveal" not in told[-1][2] and "reveal" not in past["told"]
    sent = [*(payload for _, _, payload in told), past]
    assert _leaks(sent, _kept_once_told(state, 0)) == []
