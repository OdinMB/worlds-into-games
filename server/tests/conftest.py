"""Fixtures shared across test modules."""

from collections.abc import AsyncIterator
from functools import partial
from pathlib import Path

import httpx
import pytest

from narrative_rogue.api.app import app
from narrative_rogue.api.runs import (
    get_content,
    get_seed,
    get_spend_cap,
    get_store,
    get_tellings,
)
from narrative_rogue.api.stand_ins import rehearsal
from narrative_rogue.api.tellings import Tellings
from narrative_rogue.run.store import RunStore
from tests.api_support import CAP, CONTENT, SEED, Api


@pytest.fixture
async def api(tmp_path: Path) -> AsyncIterator[Api]:
    """The run routes over a temp run store and the rehearsal arbiter with no pause."""
    store = RunStore(tmp_path / "runs", content_hash=CONTENT.content_hash())
    tellings = Tellings(store, CONTENT, partial(rehearsal, pause_s=0), retry_pauses=())
    app.dependency_overrides[get_content] = lambda: CONTENT
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_tellings] = lambda: tellings
    app.dependency_overrides[get_seed] = lambda: SEED
    app.dependency_overrides[get_spend_cap] = lambda: CAP
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            yield Api(client, store, tellings)
    finally:
        await tellings.close()
        app.dependency_overrides.clear()
