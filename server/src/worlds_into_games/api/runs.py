"""The HTTP routes of a run: the catalogue, starting a run, reading it, an action at a resting
place, an exchange of items, Set out, following a telling as server-sent events, reading a
crossed threshold again, and ending a run on the player's word.

The content, the store, the tellings, the owner's alerts, the spend cap per run and a new run's seed
come from the app's state through dependencies, which tests and a simulator fill with their own
(`api.app.AppParts`). No in-game quota or spend gate is needed before deploy: the owner caps
spend in OpenAI's dashboard, and the per-run cap (`RUN_SPEND_CAP_USD`) stays; a per-player
quota, if one is ever added, would attach here. A run is reached only by its random id, which the
player's browser remembers: no route lists or finds runs, and any number can be open at once
(ADR-0048). Every run id is checked before anything else: 404 otherwise. Reading a run, a
resting-place action, an exchange, Set out and ending the run answer 409 for a run that stands on
content ids the server no longer has (`run.stale`), before anything is saved; reading a crossed
threshold again does not, since a crossed threshold's ids never make a run stale. The four that
change a run also answer 409 once it has ended or while its threshold is being told; an action, an
exchange and Set out answer 422 with the problems when the rules refuse it, and Set out 409 for
another threshold than the run stands before, and once the run has spent its allowance (a
threshold already being told finishes).

The store is called in worker threads (`api.store_calls`), so a slow database holds up only the
player who waits for it. Every route that loads a run does it inside the run's hold
(`Tellings.hold`), up to and including its save and its check whether the run is being told, so
two requests on one run follow each other instead of saving over each other (ADR-0047).
"""

import secrets
from collections.abc import AsyncIterator, Callable
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from fastapi.responses import JSONResponse, StreamingResponse
from loguru import logger
from pydantic import BaseModel, ConfigDict, Field

from worlds_into_games.alerts.kinds import AlertKind
from worlds_into_games.alerts.owner import Alerts
from worlds_into_games.api.feed import TellingFeed, sse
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
from worlds_into_games.run.stale import missing_ids
from worlds_into_games.run.state import CREW_SIZE, RunState, SetOut
from worlds_into_games.run.store import (
    RunNotFound,
    RunStore,
    RunUnreadable,
    StoreFull,
    is_run_id,
)
from worlds_into_games.run.threshold import encounter_setup

__all__ = [
    "get_alerts",
    "get_content",
    "get_seed",
    "get_spend_cap",
    "get_store",
    "get_tellings",
    "router",
]

router = APIRouter(prefix="/api")


def get_content(request: Request) -> Content:
    return request.app.state.content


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


ContentDep = Annotated[Content, Depends(get_content)]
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


# The loads below are called inside the run's hold.


async def _load(store: RunStore, run_id: str) -> RunState:
    try:
        return await in_thread(store.load, run_id)
    except RunNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such run") from None
    except RunUnreadable as error:
        logger.error("{}", error)
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "the run cannot be read"
        ) from None


async def _load_current(store: RunStore, content: Content, run_id: str) -> RunState:
    """The run, which must stand only on content ids the loaded content has (`run.stale`): 409
    otherwise, since its view cannot be built, and nothing is saved, so the stored run stays as
    it is."""
    state = await _load(store, run_id)
    missing = missing_ids(state, content)
    if missing:
        logger.warning(
            "Run {} is refused: the content no longer has {}", state.id, ", ".join(missing)
        )
        raise HTTPException(
            status.HTTP_409_CONFLICT, "the run stands on content this server no longer has"
        )
    return state


async def _load_open(
    store: RunStore, content: Content, tellings: Tellings, run_id: str
) -> RunState:
    """The run, which must stand on content the server has and open before its next threshold:
    409 for a run on lost content, once it has ended, or while that threshold is being told,
    since a telling saves the state it started from when it ends."""
    state = await _load_current(store, content, run_id)
    if state.ended is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "the run has ended")
    if tellings.is_running(run_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "the threshold is being told")
    return state


@router.get("/content")
async def content_catalogue(content: ContentDep) -> CatalogueView:
    return catalogue_view(content)


@router.post("/runs", status_code=status.HTTP_201_CREATED, response_model=RunView)
async def start_run(
    body: NewRun, content: ContentDep, store: StoreDep, seed: SeedDep, alerts: AlertsDep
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
    logger.info("Run {} started with seed {}", state.id, state.seed)
    alerts.notify(AlertKind.run_started)
    return run_view(state, content, telling=False)


@router.get("/runs/{run_id}")
async def read_run(
    run_id: str, content: ContentDep, store: StoreDep, tellings: TellingsDep
) -> RunView:
    async with tellings.hold(run_id):
        state = await _load_current(store, content, run_id)
        return run_view(state, content, telling=tellings.is_running(run_id))


@router.get("/runs/{run_id}/history/{index}")
async def read_past(
    run_id: str, index: int, content: ContentDep, store: StoreDep, tellings: TellingsDep
) -> PastView:
    """A crossed threshold read again, `index` its place in the run's history from 0; 404 for
    one not crossed (a negative index included). Readable once the run has ended and while its
    next threshold is told: it reads the run as last saved."""
    async with tellings.hold(run_id):
        state = await _load(store, run_id)
    past = past_view(state, index, content)
    if past is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such crossing")
    return past


@router.post("/runs/{run_id}/end")
async def end_run(
    run_id: str, content: ContentDep, store: StoreDep, tellings: TellingsDep
) -> RunView:
    """Ends the run on the player's word (`left`): they mean to begin a new one."""
    async with tellings.hold(run_id):
        after = leave(await _load_open(store, content, tellings, run_id))
        await in_thread(store.save, after)
    log_run_end(after)
    return run_view(after, content, telling=False)


@router.post("/runs/{run_id}/rest/action", response_model=RunView)
async def rest_action(
    run_id: str, body: TakeAction, content: ContentDep, store: StoreDep, tellings: TellingsDep
) -> RunView | JSONResponse:
    """One action at the resting place the crew stand at."""
    return await _act(
        run_id, content, store, tellings, lambda state: take_action(state, content, body)
    )


@router.post("/runs/{run_id}/exchange", response_model=RunView)
async def exchange_items(
    run_id: str, body: Exchange, content: ContentDep, store: StoreDep, tellings: TellingsDep
) -> RunView | JSONResponse:
    """A member takes, swaps or puts down an item; free at any time before Set out."""
    return await _act(
        run_id, content, store, tellings, lambda state: exchange(state, body.member, body.item)
    )


async def _act(
    run_id: str,
    content: Content,
    store: RunStore,
    tellings: Tellings,
    action: Callable[[RunState], RunState],
) -> RunView | JSONResponse:
    """Load the run, check it is open, take the action and save; 422 with the problems when the
    rules refuse it. All of it inside the run's hold, so no Set out starts and no other action is
    saved in between."""
    async with tellings.hold(run_id):
        state = await _load_open(store, content, tellings, run_id)
        try:
            after = action(state)
        except RunRefused as refusal:
            return _refused(refusal.problems)
        await in_thread(store.save, after)
    return run_view(after, content, telling=False)


@router.post("/runs/{run_id}/set-out", status_code=status.HTTP_202_ACCEPTED, response_model=RunView)
async def set_out(
    run_id: str,
    body: SetOut,
    position: Annotated[int, Query(ge=0)],
    content: ContentDep,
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
        state = await _load_open(store, content, tellings, run_id)
        if state.position != position:
            company = content.setting.words.company
            raise HTTPException(status.HTTP_409_CONFLICT, f"the {company} has gone on from here")
        if state.spend.dollars >= spend_cap:
            raise HTTPException(status.HTTP_409_CONFLICT, "This run has spent its allowance.")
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
