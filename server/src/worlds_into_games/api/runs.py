"""The HTTP routes of a run: the catalogue, starting a run, reading it, an action at a resting
place, an exchange of items, Set out, following a telling as server-sent events, reading a
crossed threshold again, and ending a run on the player's word.

The worlds, the store, the tellings, the owner's alerts, the spend cap per run and a new run's seed
come from the app's state through dependencies, which tests and a simulator fill with their own
(`api.app.AppParts`). A page names the world it is for (`?world=`) where it reads the catalogue or
starts a run, and nowhere else: from then on the run knows its world, and every other route takes
the content from the run (`api.loaded_run`; ADR-0064). There is no quota per player: the
owner caps spend in OpenAI's dashboard, and `RUN_SPEND_CAP_USD` caps it per run; a per-player
quota, if one is ever added, would attach here. A run is
reached only by its random id, which the player's browser remembers: no route lists or finds runs,
and any number can be open at once (ADR-0048).

Every run id is checked before anything else: 404 otherwise. Every route that loads a run answers
409 for one of a world this server does not hold. Reading a run, a resting-place action, an
exchange, Set out and ending the run answer 409 for a run that stands on content ids its world no
longer has (`run.stale`), before anything is saved; reading a crossed threshold again does not,
since a crossed threshold's ids never make a run stale. The four that change a run also answer 409
once it has ended or while its threshold is being told; an action, an exchange and Set out answer
422 with the problems when the rules refuse it, and Set out 409 for another threshold than the run
stands before, and once the run has spent its allowance (a threshold already being told finishes).

The store is called in worker threads (`api.store_calls`), so a slow database holds up only the
player who waits for it. Every route that loads a run does it inside the run's hold
(`Tellings.hold`), up to and including its save and its check whether the run is being told, so
two requests on one run follow each other instead of saving over each other (ADR-0047).
"""

import secrets
from collections.abc import AsyncIterator, Callable, Mapping
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from fastapi.responses import JSONResponse, StreamingResponse
from loguru import logger
from pydantic import BaseModel, ConfigDict, Field

from worlds_into_games.alerts.kinds import AlertKind
from worlds_into_games.alerts.owner import Alerts
from worlds_into_games.api.feed import TellingFeed, sse
from worlds_into_games.api.loaded_run import load_current, load_open, load_run
from worlds_into_games.api.store_calls import in_thread
from worlds_into_games.api.telling_end import log_run_end
from worlds_into_games.api.tellings import TellingRunning, Tellings
from worlds_into_games.api.views import (
    CatalogueView,
    PastView,
    RunView,
    catalogue_view,
    past_view,
    run_view,
)
from worlds_into_games.content.library import Content
from worlds_into_games.content.models import Id
from worlds_into_games.run.aftermath import leave
from worlds_into_games.run.exchange import exchange
from worlds_into_games.run.refused import RunRefused
from worlds_into_games.run.rest import TakeAction, take_action
from worlds_into_games.run.roll import new_run
from worlds_into_games.run.state import CREW_SIZE, RunState, SetOut
from worlds_into_games.run.store import RunStore, StoreFull, is_run_id
from worlds_into_games.run.threshold import encounter_setup

__all__ = [
    "get_alerts",
    "get_seed",
    "get_spend_cap",
    "get_store",
    "get_tellings",
    "get_world",
    "get_worlds",
    "router",
]

router = APIRouter(prefix="/api")


def get_worlds(request: Request) -> Mapping[str, Content]:
    """The worlds this server holds, by name; the first is the one it plays unasked."""
    return request.app.state.worlds


def get_world(
    worlds: Annotated[Mapping[str, Content], Depends(get_worlds)],
    world: Annotated[str | None, Query()] = None,
) -> Content:
    """The world a page names with `?world=`, by its folder; the server's first for a page that
    names none, as one opened before the site had two games does. 404 for one this server does not
    hold: after a deploy the site's new page may be up a few minutes before the server is."""
    name = next(iter(worlds)) if world is None else world
    if name not in worlds:
        # For whoever built the site for a world the server was never told of: players only read
        # that they should wait. Cut short, since anybody can write anything there.
        logger.warning("A page asked for the world {!r}; held are {}", name[:40], ", ".join(worlds))
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "This game is not ready yet. Try again in a few minutes.",
        )
    return worlds[name]


def get_store(request: Request) -> RunStore:
    return request.app.state.store


def get_tellings(request: Request) -> Tellings:
    return request.app.state.tellings


def get_alerts(request: Request) -> Alerts:
    return request.app.state.alerts


def get_seed(request: Request) -> int:
    """A new run's seed: from the app's seed source when a test or a simulator handed one in, to
    replay a road (`AppParts.seed`), a fresh random one otherwise."""
    seed = getattr(request.app.state, "seed", None)
    return seed() if seed is not None else secrets.randbits(32)


def get_spend_cap(request: Request) -> float:
    """The dollars one run may spend before Set out is refused (`RUN_SPEND_CAP_USD`)."""
    return request.app.state.spend_cap


WorldsDep = Annotated[Mapping[str, Content], Depends(get_worlds)]
WorldDep = Annotated[Content, Depends(get_world)]
StoreDep = Annotated[RunStore, Depends(get_store)]
TellingsDep = Annotated[Tellings, Depends(get_tellings)]
AlertsDep = Annotated[Alerts, Depends(get_alerts)]
SeedDep = Annotated[int, Depends(get_seed)]
SpendCapDep = Annotated[float, Depends(get_spend_cap)]


class NewRun(BaseModel):
    """Starting a run: the five crew members the player picked, or `randomize` to draw them.
    More picks than a crew holds fail validation; fewer, or ones that repeat or name nobody, are
    the roll's to refuse (`run.roll`)."""

    model_config = ConfigDict(extra="forbid")

    crew: Annotated[tuple[Id, ...], Field(max_length=CREW_SIZE)] | None = None
    randomize: bool = False


class Exchange(BaseModel):
    """An exchange: the item the member is to hold, or None to put theirs down."""

    model_config = ConfigDict(extra="forbid")

    member: Id
    item: Id | None = None


def _refused(problems: tuple[str, ...] | list[str]) -> JSONResponse:
    return JSONResponse({"problems": list(problems)}, status_code=422)


@router.get("/content")
async def content_catalogue(content: WorldDep) -> CatalogueView:
    return catalogue_view(content)


@router.post("/runs", status_code=status.HTTP_201_CREATED, response_model=RunView)
async def start_run(
    body: NewRun, content: WorldDep, store: StoreDep, seed: SeedDep, alerts: AlertsDep
) -> RunView | JSONResponse:
    """Rolls a run and keeps it; 503 while the store has no room for a new one. It takes no hold,
    since nobody else knows the run's id yet."""
    if body.randomize == (body.crew is not None):
        return _refused(["pick five crew members, or ask for them to be drawn; one of the two"])
    try:
        state = new_run(content, seed=seed, crew=body.crew)
    except RunRefused as refusal:
        return _refused(refusal.problems)
    try:
        await in_thread(store.save, state)
    except StoreFull as full:
        logger.warning("A new run was refused: {}", full)
        alerts.notify(AlertKind.runs_full)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, content.setting.words.store_full
        ) from None
    logger.info("Run {} started in {} with seed {}", state.id, state.world, state.seed)
    alerts.notify(AlertKind.run_started)
    return run_view(state, content, telling=False)


@router.get("/runs/{run_id}")
async def read_run(
    run_id: str, worlds: WorldsDep, store: StoreDep, tellings: TellingsDep
) -> RunView:
    async with tellings.hold(run_id):
        state, content = await load_current(store, worlds, run_id)
        return run_view(state, content, telling=tellings.is_running(run_id))


@router.get("/runs/{run_id}/history/{index}")
async def read_past(
    run_id: str, index: int, worlds: WorldsDep, store: StoreDep, tellings: TellingsDep
) -> PastView:
    """A crossed threshold read again, `index` its place in the run's history from 0; 404 for
    one not crossed (a negative index included). Readable once the run has ended and while its
    next threshold is told: it reads the run as last saved."""
    async with tellings.hold(run_id):
        state, content = await load_run(store, worlds, run_id)
    past = past_view(state, index, content)
    if past is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such crossing")
    return past


@router.post("/runs/{run_id}/end")
async def end_run(
    run_id: str, worlds: WorldsDep, store: StoreDep, tellings: TellingsDep
) -> RunView:
    """Ends the run on the player's word (`left`): they mean to begin a new one."""
    async with tellings.hold(run_id):
        state, content = await load_open(store, worlds, tellings, run_id)
        after = leave(state)
        await in_thread(store.save, after)
    log_run_end(after)
    return run_view(after, content, telling=False)


@router.post("/runs/{run_id}/rest/action", response_model=RunView)
async def rest_action(
    run_id: str, body: TakeAction, worlds: WorldsDep, store: StoreDep, tellings: TellingsDep
) -> RunView | JSONResponse:
    """One action at the resting place the crew stand at."""
    return await _act(
        run_id, worlds, store, tellings, lambda state, content: take_action(state, content, body)
    )


@router.post("/runs/{run_id}/exchange", response_model=RunView)
async def exchange_items(
    run_id: str, body: Exchange, worlds: WorldsDep, store: StoreDep, tellings: TellingsDep
) -> RunView | JSONResponse:
    """A member takes, swaps or puts down an item; free at any time before Set out."""
    return await _act(
        run_id, worlds, store, tellings, lambda state, _: exchange(state, body.member, body.item)
    )


async def _act(
    run_id: str,
    worlds: Mapping[str, Content],
    store: RunStore,
    tellings: Tellings,
    action: Callable[[RunState, Content], RunState],
) -> RunView | JSONResponse:
    """Load the run, check it is open, take the action in its world and save; 422 with the problems
    when the rules refuse it. All of it inside the run's hold, so no Set out starts and no other
    action is saved in between."""
    async with tellings.hold(run_id):
        state, content = await load_open(store, worlds, tellings, run_id)
        try:
            after = action(state, content)
        except RunRefused as refusal:
            return _refused(refusal.problems)
        await in_thread(store.save, after)
    return run_view(after, content, telling=False)


@router.post("/runs/{run_id}/set-out", status_code=status.HTTP_202_ACCEPTED, response_model=RunView)
async def set_out(
    run_id: str,
    body: SetOut,
    position: Annotated[int, Query(ge=0)],
    worlds: WorldsDep,
    store: StoreDep,
    tellings: TellingsDep,
    spend_cap: SpendCapDep,
) -> RunView | JSONResponse:
    """Commits the loadout to the threshold at `position`, the one the player's page shows. A run
    that has gone on from it answers 409: the page never heard that its Set out was taken, or a
    second tab played on, and the loadout would be told, and paid for, at a threshold the player
    has not seen.

    The run is saved as it stands before its story is asked for. A store that can be read but not
    written, its disk full, would lose the story and what it cost, so the spend cap would never
    count it: here the save fails as any action's does, and nothing is paid for."""
    async with tellings.hold(run_id):
        state, content = await load_open(store, worlds, tellings, run_id)
        if state.position != position:
            company = content.setting.words.company
            raise HTTPException(status.HTTP_409_CONFLICT, f"the {company} has gone on from here")
        if state.spend.against_cap >= spend_cap:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "This run has used up its allowance of stories. Begin a new run in Settings.",
            )
        try:
            setup = encounter_setup(state, content, body)
            await in_thread(store.save, state)
            tellings.start(state, setup, body)
        except RunRefused as refusal:
            return _refused(refusal.problems)
        except TellingRunning:
            raise HTTPException(status.HTTP_409_CONFLICT, "the threshold is being told") from None
    return run_view(state, content, telling=True)


@router.get("/runs/{run_id}/telling", response_model=None)
async def follow_telling(
    run_id: str,
    tellings: TellingsDep,
    last_event_id: Annotated[str | None, Header()] = None,
) -> Response:
    """The run's latest telling as server-sent events, from its first event or after
    `Last-Event-ID`; 204 once the feed is closed and the listener has its last event, which
    stops a browser's `EventSource` from reconnecting."""
    if not is_run_id(run_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such run")
    feed = tellings.feed(run_id)
    if feed is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "the run has no telling to follow")
    after = _event_number(last_event_id)
    if feed.closed and after >= feed.last_id:
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    return StreamingResponse(
        _stream(feed, after),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _event_number(header: str | None) -> int:
    try:
        return max(int(header), 0) if header else 0
    except ValueError:
        return 0


async def _stream(feed: TellingFeed, after: int) -> AsyncIterator[str]:
    async for event in feed.listen(after):
        yield sse(event)
