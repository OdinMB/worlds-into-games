"""Loading a run for a route: the run together with the content of the world it was started in
(ADR-0064), and what the server answers where a run cannot be shown or played.

A server may hold several worlds, and a run names its own (`RunState.world`). So no route picks the
content for a run: it takes the pair from here. Every function is called inside the run's hold
(`Tellings.hold`), and none saves anything, so a refused run stays as it is stored.
"""

from collections.abc import Mapping

from fastapi import HTTPException, status
from loguru import logger

from worlds_into_games.api.store_calls import in_thread
from worlds_into_games.api.tellings import Tellings
from worlds_into_games.content.library import Content
from worlds_into_games.run.stale import missing_ids
from worlds_into_games.run.state import RunState
from worlds_into_games.run.store import RunNotFound, RunStore, RunUnreadable

__all__ = ["load_current", "load_open", "load_run"]


async def load_run(
    store: RunStore, worlds: Mapping[str, Content], run_id: str
) -> tuple[RunState, Content]:
    """The run and its world's content: 404 for a run the store does not hold, 500 for one that no
    longer reads as a run, and 409 for one of a world this server does not hold. A run rolled on
    other content than its world has now is logged as a warning."""
    try:
        state = await in_thread(store.load, run_id)
    except RunNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such run") from None
    except RunUnreadable:
        logger.exception("Run {} cannot be read", run_id)
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, "the run cannot be read"
        ) from None
    content = worlds.get(state.world)
    if content is None:
        logger.warning(
            "Run {} is refused: it is of the world {}, which this server does not hold",
            state.id,
            state.world,
        )
        raise HTTPException(
            status.HTTP_409_CONFLICT, "the run is of a world this server does not hold"
        )
    if state.content_hash != content.content_hash():
        logger.warning(
            "Run {} was rolled on other content (hash {}, now {}); ids it names may be gone",
            state.id,
            state.content_hash,
            content.content_hash(),
        )
    return state, content


async def load_current(
    store: RunStore, worlds: Mapping[str, Content], run_id: str
) -> tuple[RunState, Content]:
    """The run as `load_run` gives it, which must stand only on content ids its world still has
    (`run.stale`): 409 otherwise, since its view cannot be built."""
    state, content = await load_run(store, worlds, run_id)
    missing = missing_ids(state, content)
    if missing:
        logger.warning(
            "Run {} is refused: the content no longer has {}", state.id, ", ".join(missing)
        )
        raise HTTPException(
            status.HTTP_409_CONFLICT, "the run stands on content this server no longer has"
        )
    return state, content


async def load_open(
    store: RunStore, worlds: Mapping[str, Content], tellings: Tellings, run_id: str
) -> tuple[RunState, Content]:
    """The run as `load_current` gives it, which must be open before its next threshold: 409 once
    it has ended, or while that threshold is being told, since a telling saves the state it started
    from when it ends."""
    state, content = await load_current(store, worlds, run_id)
    if state.ended is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "the run has ended")
    if tellings.is_running(run_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "the threshold is being told")
    return state, content
