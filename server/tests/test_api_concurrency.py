"""What happens to a run when two things reach it at once: the store is called off the event loop,
so between a run's load and its save anything else may run, and only the run's hold keeps the two
apart (ADR-0047). Shutdown is here too: what a telling under way keeps when the server stops.

Each test stops one store call in its worker thread (`_stop_next`) and lets the other side go on
until it is done or waits for the hold (`_done_or_waiting`), so no test depends on timing: without
the hold the other side finishes in between, and the outcome shows it.
"""

import asyncio
import threading
from collections.abc import Coroutine
from typing import Any, Literal

import httpx
import pytest

from tests.api_support import Api, events, hold_tellings
from worlds_into_games.api import tellings as tellings_module
from worlds_into_games.run.state import RunState


class _Stop:
    """One store call stopped in its thread: `reached` once it is there, going on when opened."""

    def __init__(self) -> None:
        self.reached = asyncio.Event()
        self._loop = asyncio.get_running_loop()
        self._opened = threading.Event()

    def open(self) -> None:
        self._opened.set()

    def wait(self) -> None:
        self._loop.call_soon_threadsafe(self.reached.set)
        assert self._opened.wait(timeout=5), "the stopped store call was never let go"


def _stop_next(monkeypatch: pytest.MonkeyPatch, api: Api, call: str) -> _Stop:
    """Stops the store's next `load` once it has read the run, or its next `save` before it
    writes; every later call goes straight through."""
    stop = _Stop()
    pending = [stop]
    load, save = api.store.load, api.store.save

    def stopped_load(run_id: str) -> RunState:
        state = load(run_id)
        if pending:
            pending.pop().wait()
        return state

    def stopped_save(state: RunState) -> None:
        if pending:
            pending.pop().wait()
        save(state)

    monkeypatch.setattr(api.store, call, {"load": stopped_load, "save": stopped_save}[call])
    return stop


async def _told_and_being_saved(
    monkeypatch: pytest.MonkeyPatch, api: Api
) -> tuple[dict[str, Any], _Stop]:
    """A run whose first threshold has been told, stopped at the save of its crossing: the save its
    Set out makes before the story is done by then."""
    gate = hold_tellings(monkeypatch)
    run = await api.start()
    await api.set_out(run)
    stop = _stop_next(monkeypatch, api, "save")
    gate.set()
    await stop.reached.wait()
    return run, stop


@pytest.fixture
def waiting(monkeypatch: pytest.MonkeyPatch) -> asyncio.Event:
    """Set once anything waits for a hold somebody else has."""
    waits = asyncio.Event()

    class WatchedLock(asyncio.Lock):
        async def acquire(self) -> Literal[True]:
            if self.locked():
                waits.set()
            return await super().acquire()

    monkeypatch.setattr(asyncio, "Lock", WatchedLock)
    return waits


async def _done_or_waiting(task: asyncio.Task[Any], waiting: asyncio.Event) -> None:
    waits = asyncio.create_task(waiting.wait())
    await asyncio.wait({task, waits}, return_when=asyncio.FIRST_COMPLETED)
    waits.cancel()


def _start(request: Coroutine[Any, Any, httpx.Response]) -> asyncio.Task[httpx.Response]:
    return asyncio.create_task(request)


def _put_down(api: Api, run: dict[str, Any], member: int) -> asyncio.Task[httpx.Response]:
    body = {"member": run["crew"][member]["member"], "item": None}
    return _start(api.exchange(run["id"], body))


def _hands(api: Api, run: dict[str, Any]) -> list[str | None]:
    return [member.item for member in api.store.load(run["id"]).crew]


# --- two requests on one run ---------------------------------------------------------------------


async def test_two_exchanges_sent_together_both_hold(
    api: Api, waiting: asyncio.Event, monkeypatch: pytest.MonkeyPatch
):
    run = await api.start()
    stop = _stop_next(monkeypatch, api, "save")
    first = _put_down(api, run, 0)
    await stop.reached.wait()
    second = _put_down(api, run, 1)
    await _done_or_waiting(second, waiting)
    stop.open()
    assert [(await first).status_code, (await second).status_code] == [200, 200]
    assert _hands(api, run)[:2] == [None, None]


async def test_two_set_outs_sent_together_start_one_telling(
    api: Api, waiting: asyncio.Event, monkeypatch: pytest.MonkeyPatch
):
    tellings: list[None] = []
    real_tell = tellings_module.tell

    async def counted_tell(*args: Any, **kwargs: Any) -> Any:
        tellings.append(None)
        return await real_tell(*args, **kwargs)

    monkeypatch.setattr(tellings_module, "tell", counted_tell)
    run = await api.start()
    stop = _stop_next(monkeypatch, api, "load")

    async def set_out_and_hear_the_end() -> httpx.Response:
        response = await api.set_out(run)
        await api.follow(run["id"])
        return response

    first = _start(api.set_out(run))
    await stop.reached.wait()
    second = _start(set_out_and_hear_the_end())
    await _done_or_waiting(second, waiting)
    stop.open()
    assert [(await first).status_code, (await second).status_code] == [202, 409]
    await api.follow(run["id"])
    assert len(tellings) == 1
    assert api.store.load(run["id"]).position == 1


async def test_a_request_cancelled_while_it_saves_loses_no_later_action(
    api: Api, waiting: asyncio.Event, monkeypatch: pytest.MonkeyPatch
):
    """The thread that saves goes on when its request is cancelled, so the run stays held until
    it is done: let go before, it would write over what a later request has saved."""
    run = await api.start()
    stop = _stop_next(monkeypatch, api, "save")
    cancelled = _put_down(api, run, 0)
    await stop.reached.wait()
    cancelled.cancel()
    later = _put_down(api, run, 1)
    await _done_or_waiting(later, waiting)
    stop.open()
    assert (await later).status_code == 200
    await asyncio.wait({cancelled})
    assert cancelled.cancelled()
    assert _hands(api, run)[:2] == [None, None]


# --- a read at the end of a telling --------------------------------------------------------------


async def test_a_read_begun_before_a_telling_ends_never_shows_its_threshold_as_not_yet_told(
    api: Api, waiting: asyncio.Event, monkeypatch: pytest.MonkeyPatch
):
    gate = hold_tellings(monkeypatch)
    run = await api.start()
    await api.set_out(run)
    stop = _stop_next(monkeypatch, api, "load")
    read = _start(api.client.get(f"/api/runs/{run['id']}"))
    await stop.reached.wait()
    ending = _start(api.follow(run["id"]))
    gate.set()
    await _done_or_waiting(ending, waiting)
    stop.open()
    shown = (await read).json()
    assert (shown["position"], shown["phase"]) == (0, "telling")
    assert events(await ending)[-1][1] == "told"


async def test_a_read_that_waits_out_the_end_of_a_telling_shows_the_run_after_it(
    api: Api, waiting: asyncio.Event, monkeypatch: pytest.MonkeyPatch
):
    run, stop = await _told_and_being_saved(monkeypatch, api)
    read = _start(api.client.get(f"/api/runs/{run['id']}"))
    await _done_or_waiting(read, waiting)
    stop.open()
    shown = (await read).json()
    assert (shown["position"], shown["phase"]) == (1, "road")


# --- other players -------------------------------------------------------------------------------


async def test_the_server_answers_others_while_a_load_is_stuck(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    run = await api.start()
    stop = _stop_next(monkeypatch, api, "load")
    stuck = _start(api.client.get(f"/api/runs/{run['id']}"))
    await stop.reached.wait()
    assert (await api.client.get("/api/health")).status_code == 200
    assert not stuck.done()
    stop.open()
    assert (await stuck).status_code == 200


# --- shutdown ------------------------------------------------------------------------------------


async def _stopping(api: Api) -> asyncio.Task[None]:
    """The tellings' close, once it has cancelled what it cancels."""
    closing = asyncio.create_task(api.tellings.close())
    await asyncio.sleep(0)
    return closing


async def test_shutdown_keeps_a_crossing_that_is_being_saved(
    api: Api, monkeypatch: pytest.MonkeyPatch
):
    run, stop = await _told_and_being_saved(monkeypatch, api)
    closing = await _stopping(api)
    stop.open()
    await closing
    assert api.store.load(run["id"]).position == 1
    assert events(await api.follow(run["id"]))[-1][1] == "told"


async def test_shutdown_keeps_a_crossing_that_waits_to_be_saved(
    api: Api, waiting: asyncio.Event
):
    run = await api.start()
    await api.set_out(run)
    async with api.tellings.hold(run["id"]):
        await asyncio.wait_for(waiting.wait(), timeout=5)
        closing = await _stopping(api)
    await closing
    assert api.store.load(run["id"]).position == 1


@pytest.mark.parametrize("begun", [True, False], ids=["begun", "before-its-first-step"])
async def test_shutdown_stops_a_telling_still_being_told_and_ends_its_feed(
    api: Api, monkeypatch: pytest.MonkeyPatch, begun: bool
):
    hold_tellings(monkeypatch)
    run = await api.start()
    await api.set_out(run)
    listener = _start(api.follow(run["id"]))
    if begun:
        await asyncio.sleep(0)
    await api.tellings.close()
    assert (await asyncio.wait_for(listener, timeout=5)).text == ""
    assert not api.tellings.is_running(run["id"])
    assert api.store.load(run["id"]).position == 0
