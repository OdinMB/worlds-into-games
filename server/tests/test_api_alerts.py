"""What the routes and the tellings tell the owner: a run that is played, a full store, and whether
each story reached the player. The recorder of the `api` fixture stands where the owner's alerts
would, so nothing here is counted or sent."""

from functools import partial
from typing import Any

import pytest

from tests.api_support import WORLDS, Api, events, hold_tellings
from worlds_into_games.alerts.kinds import AlertKind
from worlds_into_games.api import telling_end
from worlds_into_games.api import tellings as tellings_module
from worlds_into_games.api.rehearsal import rehearsal
from worlds_into_games.api.tellings import Tellings
from worlds_into_games.run.state import RunState
from worlds_into_games.run.store import StoreFull

PLAYED = ("notify", AlertKind.run_played)
FAILED = ("notify", AlertKind.stories_failing)
RECOVERED = ("recovered", AlertKind.stories_failing)


async def _last_event_and_alerts(api: Api) -> tuple[str, list[tuple[str, AlertKind]]]:
    """How the story of a new run's first threshold ends for the player, and what the owner's
    alerts heard of it."""
    run = await api.start()
    await api.set_out(run)
    followed = events(await api.follow(run["id"]))
    return followed[-1][1], api.alerts.heard


async def test_a_run_counts_as_played_once_at_its_first_told_story_and_not_before(api: Api):
    run = await api.start()
    assert api.alerts.heard == []
    for _ in range(2):
        await api.set_out(run)
        await api.follow(run["id"])
        run = (await api.client.get(f"/api/runs/{run['id']}")).json()
    assert run["position"] == 2
    assert api.alerts.heard == [RECOVERED, PLAYED, RECOVERED]


async def test_a_run_the_store_has_no_room_for_is_told_as_that(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    def full(state: RunState) -> None:
        raise StoreFull("no room")

    monkeypatch.setattr(api.store, "save", full)
    assert (await api.client.post("/api/runs", json={"randomize": True})).status_code == 503
    assert api.alerts.heard == [("notify", AlertKind.runs_full)]


async def test_a_told_story_ends_the_row_of_failures(api: Api):
    assert await _last_event_and_alerts(api) == ("told", [RECOVERED, PLAYED])


def _failing_saves(monkeypatch: pytest.MonkeyPatch, api: Api, times: int) -> None:
    """The next run starts and sets out as ever, a save each; after those the store's next `times`
    saves fail."""
    save = api.store.save
    failures = [OSError("the disk is full")] * times
    before_the_story = [None, None]

    def failing(state: RunState) -> None:
        if before_the_story:
            before_the_story.pop()
        elif failures:
            raise failures.pop()
        save(state)

    monkeypatch.setattr(api.store, "save", failing)


async def test_a_story_saved_at_the_second_try_is_no_failure(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    _failing_saves(monkeypatch, api, 1)
    assert await _last_event_and_alerts(api) == ("told", [RECOVERED, PLAYED])


async def test_a_story_that_cannot_be_saved_is_a_failure(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    _failing_saves(monkeypatch, api, 2)
    assert await _last_event_and_alerts(api) == ("untold", [FAILED])


async def test_a_story_no_attempt_could_tell_is_a_failure(api: Api):
    def no_model(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("no model answers")

    tellings = Tellings(api.store, WORLDS, no_model, retry_pauses=(), alerts=api.alerts)
    api.tell_with(tellings)
    assert await _last_event_and_alerts(api) == ("untold", [FAILED])
    await tellings.close()


async def test_a_telling_that_breaks_is_a_failure(api: Api, monkeypatch: pytest.MonkeyPatch):
    async def broken(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("a bug in telling")

    monkeypatch.setattr(tellings_module, "tell", broken)
    assert await _last_event_and_alerts(api) == ("untold", [FAILED])


async def test_a_story_whose_end_can_be_shown_in_no_way_is_a_failure(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    """A bug in the run's view breaks the `untold` event as well as the `told` one."""

    def broken(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("a bug in the view")

    monkeypatch.setattr(telling_end, "told_event", broken)
    monkeypatch.setattr(telling_end, "untold_event", broken)
    last, heard = await _last_event_and_alerts(api)
    assert last not in ("told", "untold")
    assert heard == [FAILED]


async def test_a_story_the_shutdown_stops_is_neither(api: Api, monkeypatch: pytest.MonkeyPatch):
    hold_tellings(monkeypatch)
    run = await api.start()
    await api.set_out(run)
    await api.tellings.close()
    assert api.alerts.heard == []


async def test_tellings_given_no_alerts_tell_as_ever(api: Api):
    tellings = Tellings(api.store, WORLDS, partial(rehearsal, pause_s=0), retry_pauses=())
    api.tell_with(tellings)
    assert await _last_event_and_alerts(api) == ("told", [])
    await tellings.close()
