"""Fixtures shared across test modules."""

from collections.abc import AsyncIterator
from functools import partial
from pathlib import Path

import httpx
import pytest

from narrative_rogue.api.app import AppParts, create_app
from narrative_rogue.api.stand_ins import rehearsal
from narrative_rogue.api.tellings import Tellings
from narrative_rogue.run.store import RunStore
from narrative_rogue.settings import load_settings
from tests.api_support import CAP, CONTENT, SEED, Api


@pytest.fixture
async def api(tmp_path: Path) -> AsyncIterator[Api]:
    """The run routes on an app of their own, over a temp run store and the rehearsal arbiter
    with no pause, every run on `SEED`."""
    store = RunStore(tmp_path / "runs", content_hash=CONTENT.content_hash())
    tellings = Tellings(store, CONTENT, partial(rehearsal, pause_s=0), retry_pauses=())
    settings = load_settings({"ARBITER": "rehearsal", "RUN_SPEND_CAP_USD": str(CAP)})
    app = create_app(
        settings,
        parts=AppParts(CONTENT, store, tellings, seed=lambda: SEED),
        configure_logging=False,
    )
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            yield Api(client, app, store, tellings)
    finally:
        await tellings.close()
