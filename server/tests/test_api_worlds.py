"""One server that holds two worlds (ADR-0064): a run is started in the one its page names, and from
then on is read, played and told in it, whatever else the server holds. A run of a world the server
does not hold is refused and stays as it is, and one from before runs named their world is Salt
Caravan's."""

import shutil
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import httpx
import pytest

from tests.api_support import CONTENT, LOOKOUT, Api, events, serving, walkers
from tests.ferry_support import FERRY, load_ferry, put_ferry
from tests.run_support import shipped_content
from worlds_into_games.content.library import Content
from worlds_into_games.content.models import Challenge, RestingPlace

SALT_CARAVAN = "salt_caravan"
# What the names of the ferry's challenges and resting places begin with.
MARK = "Aboard: "
# A run stored on 2026-12-29 by commit b949b59, before a run named its world: three thresholds
# crossed, a resting place visited, and the fourth just told. No later code can write another, so if
# Salt Caravan ever loses an id it stands on, change that id in the file by hand.
OLDER_RUN = Path(__file__).parent / "fixtures" / "runs" / "before_worlds.json"


@pytest.fixture(scope="module")
def ferry(tmp_path_factory: pytest.TempPathFactory) -> Content:
    """The night ferry, with somebody aboard whom Salt Caravan does not have. It shares the
    shipped challenges and resting places, so each has a name of its own here: whatever is shown
    of a run then tells which world it was drawn from."""
    worlds = tmp_path_factory.mktemp("worlds")
    put_ferry(worlds)
    content = load_ferry(worlds)
    named = {piece.id: f"{MARK}{piece.name}" for piece in _places(CONTENT)}
    shared = [*content.challenges.values(), *content.resting_places.values(), LOOKOUT]
    return content.with_replaced(
        [
            content.crew["halima"].model_copy(update={"name": "The Stoker"}),
            *(piece.model_copy(update={"name": named[piece.id]}) for piece in shared),
        ]
    )


def _places(content: Content) -> list[Challenge | RestingPlace]:
    return [*content.challenges.values(), *content.resting_places.values()]


def _drawn_from(shown: Any) -> set[str]:
    """The worlds whose challenges and resting places are named in a response."""
    if isinstance(shown, dict):
        shown = list(shown.values())
    if isinstance(shown, list):
        return set[str]().union(*(_drawn_from(part) for part in shown))
    names = {piece.name for piece in _places(CONTENT)}
    if shown in names:
        return {SALT_CARAVAN}
    marked = isinstance(shown, str) and shown.removeprefix(MARK) in names
    return {FERRY} if marked else set()


@pytest.fixture
async def both(tmp_path: Path, ferry: Content) -> AsyncIterator[Api]:
    async with serving(tmp_path / "runs", CONTENT, ferry) as api:
        yield api


async def _told(api: Api, run: dict[str, Any]) -> str:
    """Set out from where the run stands; the whole telling, as sent."""
    out = await api.set_out(run)
    assert out.status_code == 202, out.text
    telling = await api.follow(run["id"])
    assert events(telling)[-1][1] == "told"
    return telling.text


# --- starting a run in a world -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("world", "own_words", "the_others"),
    [
        (SALT_CARAVAN, "The road goes on beyond the threshold.", "The ferry pushes on"),
        (FERRY, "The ferry pushes on into the fog.", "The road goes on"),
    ],
)
async def test_a_run_is_told_in_the_words_of_the_world_it_was_started_in(
    both: Api, world: str, own_words: str, the_others: str
):
    run = await both.start(world=world)
    told = await _told(both, run)
    assert own_words in told
    assert the_others not in told
    assert (await both.client.get(f"/api/runs/{run['id']}")).json()["position"] == 1
    assert both.store.load(run["id"]).world == world


@pytest.mark.parametrize("world", [SALT_CARAVAN, FERRY])
async def test_whatever_is_shown_of_a_run_is_drawn_from_its_own_world(both: Api, world: str):
    """At every route, from the start to the resting place before the fourth threshold and the
    end the player makes."""
    run = await both.start(world=world)
    address = f"/api/runs/{run['id']}"
    shown = {"start": run}
    for _ in range(3):
        out = await both.set_out(run)
        shown["set-out"] = out.json()
        shown["told"] = events(await both.follow(run["id"]))[-1][2]
        run = (await both.client.get(address)).json()
    shown["read"] = run
    shown["history"] = (await both.client.get(f"{address}/history/0")).json()
    assert run["rest"]["place"] == LOOKOUT.id
    for path, body in {
        "exchange": {"member": walkers(run)[0], "item": None},
        "rest/action": {"action": "test-part"},
        "end": {},
    }.items():
        answer = await both.client.post(f"{address}/{path}", json=body)
        assert answer.status_code == 200, answer.text
        shown[path] = answer.json()
    assert {route: _drawn_from(answer) for route, answer in shown.items()} == dict.fromkeys(
        shown, {world}
    )


async def test_a_page_that_names_no_world_starts_a_run_in_the_first(both: Api):
    # As one opened before the site had two games does.
    run = await both.start()
    assert both.store.load(run["id"]).world == SALT_CARAVAN


@pytest.mark.parametrize("world", ["heist", "", "../salt_caravan"])
async def test_a_world_the_server_does_not_hold_starts_no_run(
    both: Api, tmp_path: Path, world: str
):
    answer = await both.client.post(
        "/api/runs", params={"world": world}, json={"randomize": True}
    )
    assert answer.status_code == 404
    assert "not ready yet" in answer.json()["detail"]
    assert not (tmp_path / "runs").exists()
    assert (await both.client.get("/api/content", params={"world": world})).status_code == 404


async def test_the_catalogue_is_the_one_of_the_world_asked_for(both: Api):
    async def crew(**params: str) -> list[str]:
        catalogue = (await both.client.get("/api/content", params=params)).json()
        return [member["name"] for member in catalogue["crew"]]

    assert "The Stoker" in await crew(world=FERRY)
    assert "The Stoker" not in await crew(world=SALT_CARAVAN)
    assert await crew() == await crew(world=SALT_CARAVAN)


# --- a run of a world the server does not hold ---------------------------------------------------

_LOADING: dict[str, dict[str, Any] | None] = {
    "": None,
    "/history/0": None,
    "/set-out?position=1": {"forward": []},
    "/rest/action": {"action": "salt-market-gate-talk"},
    "/exchange": {"member": "halima", "item": None},
    "/end": {},
}


async def test_a_run_of_a_world_not_held_is_refused_wherever_it_is_loaded_and_stays_as_stored(
    both: Api, tmp_path: Path, warned: list[str]
):
    run = await both.start(world=FERRY)
    await _told(both, run)
    file = tmp_path / "runs" / f"{run['id']}.json"
    before = file.read_bytes()
    async with serving(tmp_path / "runs", shipped_content()) as alone:
        for path, body in _LOADING.items():
            address = f"/api/runs/{run['id']}{path}"
            answer: httpx.Response = await (
                alone.client.get(address)
                if body is None
                else alone.client.post(address, json=body)
            )
            assert answer.status_code == 409, path
            assert "world" in answer.json()["detail"], path
    assert file.read_bytes() == before
    assert any(run["id"] in line and FERRY in line for line in warned)
    # The server that has its world plays on with it.
    assert (await both.client.get(f"/api/runs/{run['id']}")).status_code == 200


# --- a run rolled on other content ---------------------------------------------------------------


async def test_only_a_run_rolled_on_other_content_of_its_world_is_warned_of(
    both: Api, warned: list[str]
):
    for world in (SALT_CARAVAN, FERRY):
        run = await both.start(world=world)
        address = f"/api/runs/{run['id']}"
        assert (await both.client.get(address)).json() == run
        assert not any(run["id"] in line for line in warned), world
        state = both.store.load(run["id"])
        both.store.save(state.model_copy(update={"content_hash": "older"}))
        assert (await both.client.get(address)).json() == run
        assert any(run["id"] in line and "older" in line for line in warned), world


# --- a run from before runs named their world ----------------------------------------------------


async def test_a_run_stored_before_runs_named_their_world_plays_on_as_salt_caravans(
    ferry: Content, tmp_path: Path
):
    runs = tmp_path / "runs"
    runs.mkdir()
    stored = shutil.copy(OLDER_RUN, runs / "44444444444444448444444444444444.json")
    # Even where another world is the first the server holds.
    async with serving(runs, ferry, shipped_content()) as api:
        address = "/api/runs/44444444444444448444444444444444"
        run = (await api.client.get(address)).json()
        crossed = len(run["history"])
        assert (run["position"], crossed) == (4, 4)
        assert "The road goes on beyond the threshold." in await _told(api, run)
        after = (await api.client.get(address)).json()
        assert len(after["history"]) == crossed + 1
        assert after["history"][:crossed] == run["history"]
        assert (await api.past(run["id"], 0)).status_code == 200
    # Stored as it was, so that a server from before could still read it.
    assert '"world"' not in Path(stored).read_text(encoding="utf-8")
