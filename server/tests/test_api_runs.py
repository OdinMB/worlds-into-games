"""The run's HTTP routes end to end, on a temp store and the rehearsal arbiter with no pause:
start a run with a picked or drawn crew, read it, the night's actions, Set out, follow the
telling to its end, read a crossing again, end a run, the spend cap, a whole road, and what the
player may never see before a threshold is crossed."""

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
from narrative_rogue.content.models import SLOT_NAMES
from narrative_rogue.run.roll import new_run
from narrative_rogue.run.state import RecordedConsequence, RunEnd, RunState, Spend
from narrative_rogue.run.store import RunStore
from narrative_rogue.run.telling import Untold
from tests.run_support import five, roster_ids, shipped_content

CONTENT = shipped_content()
# The spend cap per run the tests' app answers with.
CAP = 0.10
# A seed whose first two thresholds each have a rumour heard, so the leak test sees one before
# and one after the first crossing.
SEED = next(
    seed
    for seed in range(1000)
    if all(threshold.rumours for threshold in new_run(CONTENT, seed=seed, crew=five()).road[:2])
)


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

    async def night(self, run_id: str, action: str, body: dict[str, Any]) -> httpx.Response:
        return await self.client.post(f"/api/runs/{run_id}/night/{action}", json=body)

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
    assert run["phase"] == "night"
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


async def test_no_current_run_before_one_starts(api: Api):
    assert (await api.client.get("/api/runs/current")).status_code == 404


async def test_a_second_run_cannot_start_while_one_is_open(api: Api):
    await api.start()
    response = await api.client.post("/api/runs", json={"randomize": True})
    assert response.status_code == 409


async def test_the_catalogue_lists_the_crew_to_pick_from(api: Api):
    catalogue = (await api.client.get("/api/content")).json()
    assert [member["id"] for member in catalogue["crew"]] == list(roster_ids())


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
    assert after["phase"] == "night"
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


_POSTED: dict[str, dict[str, Any]] = {
    "/set-out": {"forward": []},
    "/night/job": {"kind": "scout", "member": "halima", "part": "asks"},
    "/night/ask": {"member": "halima"},
    "/night/exchange": {"member": "halima", "item": None},
    "/end": {},
}


@pytest.mark.parametrize("path", ["", "/telling", "/history/0", *_POSTED])
async def test_a_malformed_or_unknown_run_id_is_not_found(api: Api, path: str):
    for run_id in ("..%2Fx", "not-a-run", "0" * 32):
        method = api.client.post if path in _POSTED else api.client.get
        kwargs: dict[str, Any] = {"json": _POSTED[path]} if path in _POSTED else {}
        response = await method(f"/api/runs/{run_id}{path}", **kwargs)
        assert response.status_code == 404, (run_id, path)


async def test_a_run_never_told_has_no_telling_to_follow(api: Api):
    run = await api.start()
    assert (await api.follow(run["id"])).status_code == 404


async def test_a_failure_while_applying_the_outcome_ends_untold_and_keeps_the_run(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    def broken(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("a bug in applying the outcome")

    monkeypatch.setattr(tellings_module, "apply_resolution", broken)
    run = await api.start()
    saved = api.store.load(run["id"])
    await api.set_out(run)
    told = events(await api.follow(run["id"]))
    assert told[-1][1] == "untold"
    assert told[-1][2]["failure"] == "error"
    assert api.store.load(run["id"]) == saved
    assert (await api.client.get(f"/api/runs/{run['id']}")).json()["phase"] == "night"


# --- the night -----------------------------------------------------------------------------------


def _walkers(run: dict[str, Any]) -> list[str]:
    return [member["member"] for member in run["crew"] if member["status"] != "lost"]


async def test_a_scout_answers_with_its_part_face_up_and_its_worker_weary(api: Api):
    run = await api.start()
    worker = _walkers(run)[0]
    response = await api.night(run["id"], "job", {"kind": "scout", "member": worker,
                                                  "part": "forbids"})
    assert response.status_code == 200, response.text
    after = response.json()
    assert [part["slot"] for part in after["next"]["face_up"]] == ["forbids"]
    assert "forbids" not in [part["slot"] for part in after["next"]["face_down"]]
    assert after["night"]["jobs_left"] == run["night"]["jobs_left"] - 1
    assert {m["member"]: m["status"] for m in after["crew"]}[worker] == "weary"
    assert (await api.client.get(f"/api/runs/{run['id']}")).json() == after


async def test_a_tend_answers_with_the_wound_scarred_and_a_spare_paid(api: Api):
    run = await api.start()
    state = api.store.load(run["id"])
    patient = state.crew[0].model_copy(update={"wounds": ("torn-sole",)})
    api.store.save(state.model_copy(update={"crew": (patient, *state.crew[1:])}))
    body = {"kind": "tend", "member": patient.member, "patient": patient.member,
            "wound": "torn-sole", "item": state.spares[0]}
    response = await api.night(run["id"], "job", body)
    assert response.status_code == 200, response.text
    tended = response.json()["crew"][0]
    assert tended["wounds"] == [] and [scar["id"] for scar in tended["scars"]] == ["hard-soled"]
    assert len(response.json()["spares"]) == len(state.spares) - 1


async def test_an_ask_answers_with_a_clue_told(api: Api):
    run = await api.start()
    response = await api.night(run["id"], "ask", {"member": _walkers(run)[1]})
    assert response.status_code == 200, response.text
    after = response.json()
    assert [clue["member"] for clue in after["next"]["clues"]] == [_walkers(run)[1]]
    assert after["night"]["asked"] == _walkers(run)[1]


async def test_an_exchange_answers_with_the_item_put_down(api: Api):
    run = await api.start()
    holder = run["crew"][0]
    response = await api.night(run["id"], "exchange", {"member": holder["member"], "item": None})
    assert response.status_code == 200, response.text
    after = response.json()
    assert after["crew"][0]["item"] is None
    assert after["spares"] == [*run["spares"], holder["item"]]


@pytest.mark.parametrize(
    ("action", "body"),
    [
        ("job", {"kind": "scout", "member": "nobody-here", "part": "asks"}),
        ("ask", {"member": "nobody-here"}),
        ("exchange", {"member": "nobody-here", "item": None}),
    ],
)
async def test_a_night_action_the_rules_refuse_answers_422_with_its_problems(
    api: Api, action: str, body: dict[str, Any]
):
    run = await api.start()
    response = await api.night(run["id"], action, body)
    assert response.status_code == 422
    assert any("nobody-here" in problem for problem in response.json()["problems"])


def _legal_night_bodies(run: dict[str, Any]) -> dict[str, dict[str, Any]]:
    worker = _walkers(run)[0]
    return {
        "job": {"kind": "scout", "member": worker, "part": "asks"},
        "ask": {"member": worker},
        "exchange": {"member": worker, "item": None},
    }


async def test_the_night_is_closed_once_the_run_has_ended(api: Api):
    run = await api.start()
    state = api.store.load(run["id"])
    api.store.save(state.model_copy(update={"ended": RunEnd(reason="arrived", at=7)}))
    for action, body in _legal_night_bodies(run).items():
        assert (await api.night(run["id"], action, body)).status_code == 409, action


async def test_the_night_is_closed_while_a_telling_runs(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    gate = _hold_tellings(monkeypatch)
    run = await api.start()
    assert (await api.set_out(run)).status_code == 202
    for action, body in _legal_night_bodies(run).items():
        assert (await api.night(run["id"], action, body)).status_code == 409, action
    gate.set()
    assert events(await api.follow(run["id"]))[-1][1] == "told"


async def test_after_an_untold_telling_the_night_takes_no_job_or_ask_but_an_exchange(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    async def untold(*args: Any, **kwargs: Any) -> Untold:
        return Untold(attempts=3, spend=Spend(calls=3, unreported=3), failure="refusal")

    monkeypatch.setattr(tellings_module, "tell", untold)
    run = await api.start()
    await api.set_out(run)
    assert events(await api.follow(run["id"]))[-1][1] == "untold"
    after = (await api.client.get(f"/api/runs/{run['id']}")).json()
    assert after["night"]["closed"]
    worker = _walkers(after)[1]
    for action, body in (
        ("job", {"kind": "scout", "member": worker, "part": "asks"}),
        ("ask", {"member": worker}),
    ):
        response = await api.night(run["id"], action, body)
        assert response.status_code == 422, action
        assert any("set out" in problem for problem in response.json()["problems"])
    exchanged = await api.night(run["id"], "exchange", {"member": worker, "item": None})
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
    assert (await api.client.get("/api/runs/current")).status_code == 404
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
    """What the crew know of the threshold ahead: the facts of its parts face-up and the
    wording of each clue a member told."""
    threshold = state.next_threshold
    if threshold is None:
        return set()
    facts = {CONTENT.variants[threshold.rolled.of(slot)].facts for slot in state.night.face_up}
    return facts | {CONTENT.clues[heard.clue].wording for heard in state.night.clues}


def _held_wounds(run: dict[str, Any]) -> set[str]:
    """The wound cards the crew hold, a tended one (whose scar a member carries) included."""
    scars = {scar["id"] for member in run["crew"] for scar in member["scars"]}
    held = {wound["id"] for member in run["crew"] for wound in member["wounds"]}
    return held | {card.id for card in CONTENT.wound_cards.values() if card.scar.id in scars}


def _leaks(documents: list[object], hidden: set[str]) -> list[str]:
    texts = [text for document in documents for text in _texts(document)]
    return sorted(secret for secret in hidden if any(secret in text for text in texts))


async def test_no_view_or_event_shows_what_a_threshold_not_yet_crossed_hides(api: Api):
    catalogue = (await api.client.get("/api/content")).json()
    run = await api.start()
    road = [threshold.challenge for threshold in api.store.load(run["id"]).road]

    worker, asked = _walkers(run)[:2]
    scouted = await api.night(
        run["id"], "job", {"kind": "scout", "member": worker, "part": "forbids"}
    )
    told_a_clue = await api.night(run["id"], "ask", {"member": asked})
    tonight = told_a_clue.json()
    known = _known(api.store.load(run["id"]))
    assert len(known) == 2
    assert all(any(text == fact for text in _texts(tonight)) for fact in known)

    before = [catalogue, run, scouted.json(), tonight, (await api.set_out(tonight)).json()]
    assert _leaks(before, _secrets_of(road, held_wounds=set()) - known) == []

    told = events(await api.follow(run["id"]))
    after_run = (await api.client.get(f"/api/runs/{run['id']}")).json()
    past = (await api.past(run["id"], 0)).json()
    after = [*(payload for _, _, payload in told), after_run, past]
    hidden = _secrets_of(road[1:], held_wounds=_held_wounds(after_run))
    assert _leaks(after, hidden - _known(api.store.load(run["id"]))) == []
    # The crossed threshold's reveal names its rolled parts, by design.
    reveal = told[-1][2]["reveal"]
    assert [part["slot"] for part in reveal["parts"]] == list(SLOT_NAMES)
