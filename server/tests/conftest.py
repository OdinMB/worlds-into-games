"""Fixtures shared across test modules."""

import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from loguru import logger

from tests.api_support import CONTENT, Api, serving
from tests.postgres_support import OwnSchema, database_for_tests


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--write-samples",
        action="store_true",
        help="write client/src/testing/serverSamples.ts anew (test_api_samples.py)",
    )


@pytest.fixture
async def api(tmp_path: Path) -> AsyncIterator[Api]:
    """The run routes over the shipped world with a test lookout, their runs in a temp folder."""
    async with serving(tmp_path / "runs", CONTENT) as served:
        yield served


@pytest.fixture
def warned() -> Iterator[list[str]]:
    """The warnings logged while a test runs, as written."""
    warnings: list[str] = []
    sink = logger.add(lambda message: warnings.append(str(message)), level="WARNING")
    try:
        yield warnings
    finally:
        logger.remove(sink)


@pytest.fixture
def own_schema() -> Iterator[OwnSchema]:
    """A schema of the test's own in the database `TEST_DATABASE_URL` names, dropped after it."""
    url = database_for_tests(os.environ.get("TEST_DATABASE_URL"))
    schema = OwnSchema(url, f"test_{uuid4().hex}")
    try:
        yield schema
    finally:
        schema.drop()
