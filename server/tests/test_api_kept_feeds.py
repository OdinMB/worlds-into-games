"""How long a told story can be followed again: the runs told last keep their feeds for a page that
reloads, older ones leave the server's memory, and one still being told never does."""

import asyncio
from typing import Any

import pytest

from tests.api_support import Api, events
from worlds_into_games.api import tellings as tellings_module


async def _told(api: Api) -> tuple[str, list[Any]]:
    """A new run whose first threshold has been told, and what its telling sent."""
    run = await api.start()
    return run["id"], await _tell_next(api, run)


async def _tell_next(api: Api, run: dict[str, Any]) -> list[Any]:
    assert (await api.set_out(run)).status_code == 202
    sent = events(await api.follow(run["id"]))
    assert sent[-1][1] == "told"
    return sent


async def test_the_stories_told_last_can_be_followed_again_and_older_ones_are_gone(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(tellings_module, "KEPT_FEEDS", 2)
    (first, _), *kept = [await _told(api) for _ in range(3)]
    for run_id, sent in kept:
        assert events(await api.follow(run_id)) == sent
    # As for a run never told, which the client answers by reading the run again.
    gone, never_told = await api.follow(first), await api.follow((await api.start())["id"])
    assert (gone.status_code, gone.json()) == (404, never_told.json())
    assert (await api.client.get(f"/api/runs/{first}")).json()["position"] == 1
    assert (await api.past(first, 0)).status_code == 200


async def test_a_run_told_again_counts_from_its_latest_story(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(tellings_module, "KEPT_FEEDS", 2)
    (returning, _), (between, _) = await _told(api), await _told(api)
    latest = await _tell_next(api, (await api.client.get(f"/api/runs/{returning}")).json())
    await _told(api)
    assert events(await api.follow(returning)) == latest
    assert (await api.follow(between)).status_code == 404


async def test_a_story_still_being_told_is_kept_however_many_end_meanwhile(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(tellings_module, "KEPT_FEEDS", 1)
    gate, asked, real_tell = asyncio.Event(), list[object](), tellings_module.tell

    async def first_one_held(*args: Any, **kwargs: Any) -> Any:
        asked.append(args)
        if len(asked) == 1:
            await gate.wait()
        return await real_tell(*args, **kwargs)

    monkeypatch.setattr(tellings_module, "tell", first_one_held)
    slow = await api.start()
    await api.set_out(slow)
    while not asked:
        await asyncio.sleep(0)
    for _ in range(3):
        await _told(api)
    listening = asyncio.create_task(api.follow(slow["id"]))
    gate.set()
    assert events(await listening)[-1][1] == "told"
