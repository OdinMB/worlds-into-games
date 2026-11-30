"""The HTTP routes of a run: the catalogue, starting a run, reading it, an action at a resting
place, an exchange of items, Set out, following a telling as server-sent events, reading a
crossed threshold again, and ending a run on the player's word.

The content, the store, the tellings, the spend cap per run and a new run's seed come from the
app's state through dependencies, which tests and a simulator fill with their own
(`api.app.AppParts`). No in-game quota or spend gate is needed before deploy: the owner caps
spend in OpenAI's dashboard, and the per-run cap (`RUN_SPEND_CAP_USD`) stays; a per-player
quota, if one is ever added, would attach here. Every run id is
checked before anything else: 404 otherwise. Reading a run, a resting-place action, an exchange,
Set out and ending the run answer 409 for a run that stands on content ids the server no longer
has (`run.stale`), before anything is saved; reading a crossed threshold again does not, since a
crossed threshold's ids never make a run stale. The four that change a run also answer 409 once
it has ended or while its threshold is being told; an action, an exchange and Set out answer 422
with the problems when the rules refuse it, and Set out 409 once the run has spent its allowance
(a threshold already being told finishes).
"""

import secrets
from collections.abc import AsyncIterator, Callable
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse, StreamingResponse
from loguru import logger
from pydantic import BaseModel, ConfigDict, Field

from narrative_rogue.api.feed import TellingFeed, sse
from narrative_rogue.api.tellings import TellingRunning, Tellings, log_run_end
from narrative_rogue.api.views import (
    CatalogueView,
    PastView,
    RunView,
    catalogue_view,
    past_view,
    run_view,
)
from narrative_rogue.content.library import Content
from narrative_rogue.content.models import Id
from narrative_rogue.run.aftermath import leave
from narrative_rogue.run.exchange import exchange
from narrative_rogue.run.refused import RunRefused
from narrative_rogue.run.rest import TakeAction, take_action
from narrative_rogue.run.roll import new_run
from narrative_rogue.run.stale import missing_ids
from narrative_rogue.run.state import CREW_SIZE, RunState, SetOut
from narrative_rogue.run.store import RunNotFound, RunStore, RunUnreadable, is_run_id
from narrative_rogue.run.threshold import encounter_setup

__all__ = ["get_content", "get_seed", "get_spend_cap", "get_store", "get_tellings", "router"]

router = APIRouter(prefix="/api")


def get_content(request: Request) -> Content:
    return request.app.state.content


def get_store(request: Request) -> RunStore:
    return request.app.state.store


def get_tellings(request: Request) -> Tellings:
    return request.app.state.tellings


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


def _load(store: RunStore, run_id: str) -> RunState:
    try:
        return store.load(run_id)
    except RunNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such run") from None
    except RunUnreadable as error:
        logger.error("{}", error)
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "the run cannot be read"
        ) from None


def _open_run(store: RunStore, content: Content) -> RunState | None:
    """The open run, unless it stands on content ids the loaded content no longer has
    (`run.stale`): such a run cannot be shown, so it is not offered and a new one may begin. Its
    file is left as it is."""
    state = store.latest_open()
    if state is None:
        return None
    missing = missing_ids(state, content)
    if missing:
        logger.warning(
            "Run {} is not offered: the content no longer has {}", state.id, ", ".join(missing)
        )
        return None
    return state


def _load_current(store: RunStore, content: Content, run_id: str) -> RunState:
    """The run, which must stand only on content ids the loaded content has (`run.stale`): 409
    otherwise, since its view cannot be built, and nothing is saved, so its file stays as it
    is."""
    state = _load(store, run_id)
    missing = missing_ids(state, content)
    if missing:
        logger.warning(
            "Run {} is refused: the content no longer has {}", state.id, ", ".join(missing)
        )
        raise HTTPException(
            status.HTTP_409_CONFLICT, "the run stands on content this server no longer has"
        )
    return state


def _load_open(store: RunStore, content: Content, tellings: Tellings, run_id: str) -> RunState:
    """The run, which must stand on content the server has and open before its next threshold:
    409 for a run on lost content, once it has ended, or while that threshold is being told,
    since a telling saves the state it started from when it ends."""
    state = _load_current(store, content, run_id)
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
    body: NewRun, content: ContentDep, store: StoreDep, seed: SeedDep
) -> RunView | JSONResponse:
    if body.randomize == (body.crew is not None):
        return _refused(["pick five crew members, or ask for them to be drawn; one of the two"])
    if _open_run(store, content) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "a run is open; end it first")
    try:
        state = new_run(content, seed=seed, crew=body.crew)
    except RunRefused as refusal:
        return _refused(refusal.problems)
    store.save(state)
    logger.info("Run {} started with seed {}", state.id, state.seed)
    return run_view(state, content, telling=False)


@router.get("/runs/current")
async def current_run(
    content: ContentDep, store: StoreDep, tellings: TellingsDep
) -> RunView | None:
    """The open run, or null when none is open (every saved run unreadable or dead included): a
    normal state, not a missing resource, so no 4xx for a browser to log on every start."""
    state = _open_run(store, content)
    if state is None:
        return None
    return run_view(state, content, telling=tellings.is_running(state.id))


@router.get("/runs/{run_id}")
async def read_run(
    run_id: str, content: ContentDep, store: StoreDep, tellings: TellingsDep
) -> RunView:
    state = _load_current(store, content, run_id)
    return run_view(state, content, telling=tellings.is_running(run_id))


@router.get("/runs/{run_id}/history/{index}")
async def read_past(run_id: str, index: int, content: ContentDep, store: StoreDep) -> PastView:
    """A crossed threshold read again, `index` its place in the run's history from 0; 404 for
    one not crossed (a negative index included). Readable once the run has ended and while its
    next threshold is told: it reads the run as last saved."""
    past = past_view(_load(store, run_id), index, content)
    if past is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such crossing")
    return past


@router.post("/runs/{run_id}/end")
async def end_run(
    run_id: str, content: ContentDep, store: StoreDep, tellings: TellingsDep
) -> RunView:
    """Ends the open run on the player's word (`left`), so a new one can begin."""
    after = leave(_load_open(store, content, tellings, run_id))
    store.save(after)
    log_run_end(after)
    return run_view(after, content, telling=False)


@router.post("/runs/{run_id}/rest/action", response_model=RunView)
async def rest_action(
    run_id: str, body: TakeAction, content: ContentDep, store: StoreDep, tellings: TellingsDep
) -> RunView | JSONResponse:
    """One action at the resting place the crew stand at."""
    return _act(run_id, content, store, tellings, lambda state: take_action(state, content, body))


@router.post("/runs/{run_id}/exchange", response_model=RunView)
async def exchange_items(
    run_id: str, body: Exchange, content: ContentDep, store: StoreDep, tellings: TellingsDep
) -> RunView | JSONResponse:
    """A member takes, swaps or puts down an item; free at any time before Set out."""
    return _act(
        run_id, content, store, tellings, lambda state: exchange(state, body.member, body.item)
    )


def _act(
    run_id: str,
    content: Content,
    store: RunStore,
    tellings: Tellings,
    action: Callable[[RunState], RunState],
) -> RunView | JSONResponse:
    """Load the run, check it is open, take the action and save; 422 with the problems when the
    rules refuse it. Synchronous from the check to the save, so no Set out can start between
    them on the event loop."""
    state = _load_open(store, content, tellings, run_id)
    try:
        after = action(state)
    except RunRefused as refusal:
        return _refused(refusal.problems)
    store.save(after)
    return run_view(after, content, telling=False)


@router.post("/runs/{run_id}/set-out", status_code=status.HTTP_202_ACCEPTED, response_model=RunView)
async def set_out(
    run_id: str,
    body: SetOut,
    content: ContentDep,
    store: StoreDep,
    tellings: TellingsDep,
    spend_cap: SpendCapDep,
) -> RunView | JSONResponse:
    state = _load_open(store, content, tellings, run_id)
    if state.spend.dollars >= spend_cap:
        raise HTTPException(status.HTTP_409_CONFLICT, "This run has spent its allowance.")
    try:
        setup = encounter_setup(state, content, body)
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
