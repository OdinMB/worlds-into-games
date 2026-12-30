"""One server that holds two worlds (ADR-0064), Salt Caravan and the heist: a run is started in the
one its page names, and from then on is read, played and told in it, whatever else the server holds.
A run of a world the server does not hold is refused and stays as it is, and one from before runs
named their world is Salt Caravan's."""

import json
import re
import shutil
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest

from tests.api_support import CONTENT, SEED, Api, carrier, events, paying, recons, serving
from tests.run_support import shipped_content
from tests.world_support import HEIST, SALT_CARAVAN, SALT_CARAVANS_OWN, heist_content
from worlds_into_games.content.library import Content

# A run stored on 2026-12-29 by commit b949b59, before a run named its world: three thresholds
# crossed, a resting place visited, and the fourth just told. No later code can write another, so if
# Salt Caravan ever loses an id it stands on, change that id in the file by hand.
OLDER_RUN = Path(__file__).parent / "fixtures" / "runs" / "before_worlds.json"


def _pieces(content: Content) -> set[str]:
    """The ids and names of a world's people, places and things."""
    kinds = (
        content.crew,
        content.items,
        content.rites,
        content.customs,
        content.wound_cards,
        content.conditions,
        content.challenges,
        content.resting_places,
    )
    return {text for kind in kinds for piece in kind.values() for text in (piece.id, piece.name)}


# Without what both have, a wound called Shut In.
PIECES = {
    SALT_CARAVAN: _pieces(CONTENT) - _pieces(heist_content()),
    HEIST: _pieces(heist_content()) - _pieces(CONTENT),
}


def _texts(shown: Any) -> Iterator[str]:
    """Every text in a response, keys aside."""
    if isinstance(shown, dict):
        shown = list(shown.values())
    if isinstance(shown, list):
        for part in shown:
            yield from _texts(part)
    elif isinstance(shown, str):
        yield shown


def _drawn_from(shown: Any) -> set[str]:
    """The worlds whose people, places and things a response names."""
    texts = set(_texts(shown))
    return {world for world, pieces in PIECES.items() if texts & pieces}


@pytest.fixture
async def both(tmp_path: Path) -> AsyncIterator[Api]:
    async with serving(tmp_path / "runs", CONTENT, heist_content()) as api:
        yield api


async def _told(api: Api, run: dict[str, Any], *members: str) -> str:
    """Set out from where the run stands; the whole telling, as sent."""
    out = await api.set_out(run, *members)
    assert out.status_code == 202, out.text
    telling = await api.follow(run["id"])
    assert events(telling)[-1][1] == "told"
    return telling.text


# --- starting a run in a world -------------------------------------------------------------------


@pytest.mark.parametrize("world", [SALT_CARAVAN, HEIST])
async def test_a_run_is_told_in_the_words_of_the_world_it_was_started_in(both: Api, world: str):
    epilogues = {
        name: content.setting.book.words.rehearsal_epilogue
        for name, content in both.app.state.worlds.items()
    }
    run = await both.start(world=world)
    told = await _told(both, run)
    assert {name for name, epilogue in epilogues.items() if epilogue in told} == {world}
    assert (await both.client.get(f"/api/runs/{run['id']}")).json()["position"] == 1
    assert both.store.load(run["id"]).world == world


async def _whole_road(api: Api, world: str) -> dict[str, Any]:
    """What every route answers on a run in `world`, from its start to the road's end: each
    threshold told and read again, and at each resting place an action refused, one taken and an
    item put down."""
    run = await api.start(world=world)
    address = f"/api/runs/{run['id']}"
    shown: dict[str, Any] = {"start": run}

    async def ask(route: str, path: str, body: dict[str, Any] | None = None) -> None:
        nonlocal run
        reply = await (
            api.client.get(f"{address}{path}")
            if body is None
            else api.client.post(f"{address}{path}", json=body)
        )
        assert reply.status_code == 200, reply.text
        shown[f"{route}, position {run['position']}"] = reply.json()
        if body is not None:
            run = reply.json()

    while run["end"] is None:
        position = run["position"]
        if run["rest"] is not None:
            assert recons(run), f"seed {SEED} no longer suits {world}: a place without recon"
            refused = await api.act(run["id"], {"action": "no-such-action"})
            assert refused.is_client_error
            shown[f"refused action, position {position}"] = refused.json()
            await ask("action", "/rest/action", paying(recons(run)[0], run))
            holder = carrier(run)
            assert holder is not None
            await ask("exchange", "/exchange", {"member": holder["member"], "item": None})
        walking = [member for member in run["crew"] if member["status"] != "lost"]
        fittest = min(walking, key=lambda member: len(member["wounds"]))
        out = await api.set_out(run, fittest["member"])
        assert out.status_code == 202, out.text
        shown[f"set-out, position {position}"] = out.json()
        shown[f"telling, position {position}"] = [
            data for _, _, data in events(await api.follow(run["id"]))
        ]
        run = (await api.client.get(address)).json()
        await ask("read", "")
        await ask("read again", f"/history/{position}")
    assert run["end"]["reason"] == "arrived"
    assert len(run["history"]) == 8
    return shown


@pytest.mark.parametrize("world", [SALT_CARAVAN, HEIST])
async def test_whatever_is_shown_of_a_run_is_drawn_from_its_own_world(both: Api, world: str):
    shown = await _whole_road(both, world)
    assert len([route for route in shown if route.startswith("action")]) == 2
    # A refusal names nothing.
    assert {route: _drawn_from(answer) for route, answer in shown.items()} == {
        route: set() if route.startswith("refused") else {world} for route in shown
    }


async def test_no_word_of_salt_caravans_is_in_any_answer_on_a_whole_road_through_the_heist(
    both: Api,
):
    names = re.compile(rf"\b({'|'.join(member.name for member in CONTENT.crew.values())})\b")
    # Keys and ids too.
    shown = {
        world: json.dumps(await _whole_road(both, world)) for world in (SALT_CARAVAN, HEIST)
    }
    for own in (SALT_CARAVANS_OWN, names):
        assert own.findall(shown[SALT_CARAVAN])
        assert own.findall(shown[HEIST]) == []


async def test_a_run_the_player_ends_is_shown_in_its_own_world(both: Api):
    run = await both.start(world=HEIST)
    ended = await both.end(run["id"])
    assert ended.status_code == 200, ended.text
    assert _drawn_from(ended.json()) == {HEIST}


async def test_a_page_that_names_no_world_starts_a_run_in_the_first(both: Api):
    # As one opened before the site had two games does.
    run = await both.start()
    assert both.store.load(run["id"]).world == SALT_CARAVAN


@pytest.mark.parametrize("world", ["a_strangers", "", "../salt_caravan"])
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
    async def catalogue(**params: str) -> Any:
        return (await both.client.get("/api/content", params=params)).json()

    for world in (SALT_CARAVAN, HEIST):
        assert _drawn_from(await catalogue(world=world)) == {world}
    assert await catalogue() == await catalogue(world=SALT_CARAVAN)


# --- a run of a world the server does not hold ---------------------------------------------------

_LOADING: dict[str, dict[str, Any] | None] = {
    "": None,
    "/history/0": None,
    "/set-out?position=1": {"forward": []},
    "/rest/action": {"action": "diner-gossip"},
    "/exchange": {"member": "priya", "item": None},
    "/end": {},
}


async def test_a_run_of_a_world_not_held_is_refused_wherever_it_is_loaded_and_stays_as_stored(
    both: Api, tmp_path: Path, warned: list[str]
):
    run = await both.start(world=HEIST)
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
    assert any(run["id"] in line and HEIST in line for line in warned)
    # The server that has its world plays on with it.
    assert (await both.client.get(f"/api/runs/{run['id']}")).status_code == 200


# --- a run rolled on other content ---------------------------------------------------------------


async def test_only_a_run_rolled_on_other_content_of_its_world_is_warned_of(
    both: Api, warned: list[str]
):
    for world in (SALT_CARAVAN, HEIST):
        run = await both.start(world=world)
        address = f"/api/runs/{run['id']}"
        assert (await both.client.get(address)).json() == run
        assert not any(run["id"] in line for line in warned), world
        state = both.store.load(run["id"])
        both.store.save(state.model_copy(update={"content_hash": "older"}))
        assert (await both.client.get(address)).json() == run
        assert any(run["id"] in line and "older" in line for line in warned), world


# --- a run from before runs named their world ----------------------------------------------------


async def test_a_run_stored_before_runs_named_their_world_plays_on_as_salt_caravans(tmp_path: Path):
    runs = tmp_path / "runs"
    runs.mkdir()
    stored = shutil.copy(OLDER_RUN, runs / "44444444444444448444444444444444.json")
    # Even where another world is the first the server holds.
    async with serving(runs, heist_content(), shipped_content()) as api:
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
