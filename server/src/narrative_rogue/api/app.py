"""The composition root: the content loaded once, the run store in `RUNS_DIR`, the tellings over
the model `ARBITER` names (ADR-0022, ADR-0025), the spend cap per run, and the routes.

`create_app` builds the app from one `Settings`, so a test can start one on its own settings with
`with TestClient(create_app(settings))`; `app` is built from the process environment, for uvicorn's
`narrative_rogue.api.app:app`.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from loguru import logger

from narrative_rogue.api.runs import router as runs_router
from narrative_rogue.api.stand_ins import stand_in_for
from narrative_rogue.api.tellings import Tellings
from narrative_rogue.content.loader import DEFAULT_SETTING_DIR, load_content
from narrative_rogue.logging import setup_logging
from narrative_rogue.run.store import RunStore
from narrative_rogue.settings import Settings, get_settings

__all__ = ["app", "check_arbiter_can_tell", "create_app"]


def check_arbiter_can_tell(settings: Settings) -> None:
    """Refuse to start a live arbiter without its key, rather than fail every encounter
    (ADR-0025)."""
    if settings.arbiter == "live" and not settings.openai_api_key:
        raise RuntimeError(
            "The live arbiter needs OPENAI_API_KEY (in server/.env). Without it, start with "
            "ARBITER=haiku (Claude Haiku through the Claude Code CLI, no OpenAI spend) or "
            "ARBITER=rehearsal (free placeholder episodes)."
        )


async def health() -> dict[str, str]:
    return {"status": "ok"}


def create_app(settings: Settings | None = None) -> FastAPI:
    """The app over `settings`, the process environment's when None: logging at their level,
    and a lifespan that refuses a live arbiter without its key, then puts the content, the run
    store, the tellings and the spend cap on the app's state, and stops every telling on
    shutdown."""
    if settings is None:
        settings = get_settings()
    setup_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        check_arbiter_can_tell(settings)
        logger.info("Encounters are told by the {} arbiter", settings.arbiter)
        content = load_content(DEFAULT_SETTING_DIR)
        store = RunStore(settings.runs_dir, content_hash=content.content_hash())
        tellings = Tellings(store, content, stand_in_for(settings.arbiter))
        app.state.content = content
        app.state.store = store
        app.state.tellings = tellings
        app.state.spend_cap = settings.run_spend_cap_usd
        try:
            yield
        finally:
            await tellings.close()

    built = FastAPI(title="Salt Caravan", version="0.1.0", lifespan=lifespan)
    built.include_router(runs_router)
    built.add_api_route("/api/health", health, methods=["GET"])
    return built


app = create_app()
