"""What a logged failure tells: where it happened, and none of the values it happened with."""

import io
from collections.abc import Iterator
from contextlib import redirect_stderr

import pytest
from loguru import logger

from worlds_into_games.logging import setup_logging


@pytest.fixture
def written() -> Iterator[io.StringIO]:
    """What the server's own log writes while a test runs."""
    stream = io.StringIO()
    with redirect_stderr(stream):
        setup_logging("DEBUG")
        yield stream
    setup_logging("DEBUG")


def _connect(address: str) -> None:
    raise ConnectionError(len(address))


def test_a_logged_traceback_holds_no_values(written: io.StringIO):
    """The values in a frame can be the database's address or a key."""
    address = "a-value-nobody-may-read"
    try:
        _connect(address)
    except ConnectionError:
        logger.exception("It failed")
    said = written.getvalue()
    assert "_connect" in said
    assert "a-value-nobody-may-read" not in said
