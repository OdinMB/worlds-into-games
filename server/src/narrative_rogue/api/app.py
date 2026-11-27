"""The composition root: the content loaded once, the run store, the tellings over the model
`ARBITER` names (ADR-0022), the spend cap per run, and the routes."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from narrative_rogue.api.runs import router as runs_router
from narrative_rogue.api.stand_ins import stand_in_for
from narrative_rogue.api.tellings import Tellings
from narrative_rogue.content.loader import DEFAULT_SETTING_DIR, load_content
from narrative_rogue.logging import setup_logging
from narrative_rogue.run.store import RUNS_DIR, RunStore
from narrative_rogue.settings import get_settings

settings = get_settings()
setup_logging(settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    content = load_content(DEFAULT_SETTING_DIR)
    store = RunStore(RUNS_DIR, content_hash=content.content_hash())
    tellings = Tellings(store, content, stand_in_for(settings.arbiter))
    app.state.content = content
    app.state.store = store
    app.state.tellings = tellings
    app.state.spend_cap = settings.run_spend_cap_usd
    try:
        yield
    finally:
        await tellings.close()


app = FastAPI(title="Who Goes Through", version="0.1.0", lifespan=lifespan)
app.include_router(runs_router)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
