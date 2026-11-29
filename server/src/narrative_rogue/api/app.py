"""The composition root: the content loaded once, the run store in `RUNS_DIR`, the tellings over
the model `ARBITER` names (ADR-0022, ADR-0025), the spend cap per run, and the routes."""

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

settings = get_settings()
setup_logging(settings.log_level)


def check_arbiter_can_tell(settings: Settings) -> None:
    """Refuse to start a live arbiter without its key, rather than fail every encounter
    (ADR-0025)."""
    if settings.arbiter == "live" and not settings.openai_api_key:
        raise RuntimeError(
            "The live arbiter needs OPENAI_API_KEY (in server/.env). Without it, start with "
            "ARBITER=haiku (Claude Haiku through the Claude Code CLI, no OpenAI spend) or "
            "ARBITER=rehearsal (free placeholder episodes)."
        )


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


app = FastAPI(title="Salt Caravan", version="0.1.0", lifespan=lifespan)
app.include_router(runs_router)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
