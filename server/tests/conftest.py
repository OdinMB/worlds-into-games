"""Fixtures shared across test modules."""

import os
from collections.abc import AsyncIterator, Iterator
from functools import partial
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from tests.api_support import CAP, CONTENT, SEED, Api, RecordedAlerts
from tests.postgres_support import OwnSchema, database_for_tests
from worlds_into_games.api.app import AppParts, create_app
from worlds_into_games.api.stand_ins import rehearsal
from worlds_into_games.api.tellings import Tellings
from worlds_into_games.run.file_store import FileRunStore
from worlds_into_games.settings import load_settings


@pytest.fixture
async def api(tmp_path: Path) -> AsyncIterator[Api]:
    """The run routes on an app of their own, over a temp run store and the rehearsal arbiter
    with no pause, every run on `SEED`."""
    store = FileRunStore(tmp_path / "runs", content_hash=CONTENT.content_hash())
    alerts = RecordedAlerts()
    tellings = Tellings(
        store, CONTENT, partial(rehearsal, pause_s=0), retry_pauses=(), alerts=alerts
    )
    settings = load_settings({"ARBITER": "rehearsal", "RUN_SPEND_CAP_USD": str(CAP)})
    app = create_app(
        settings,
        parts=AppParts(CONTENT, store, tellings, seed=lambda: SEED, alerts=alerts),
        configure_logging=False,
    )
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            yield Api(client, app, store, tellings, alerts)
    finally:
        await tellings.close()


@pytest.fixture
def own_schema() -> Iterator[OwnSchema]:
    """A schema of the test's own in the database `TEST_DATABASE_URL` names, dropped after it."""
    url = database_for_tests(os.environ.get("TEST_DATABASE_URL"))
    schema = OwnSchema(url, f"test_{uuid4().hex}")
    try:
        yield schema
    finally:
        schema.drop()
