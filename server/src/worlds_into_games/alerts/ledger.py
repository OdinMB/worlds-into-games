"""The table `alerts`: one row per kind of owner alert, with its counts and its last push, beside
the runs in the game's schema (ADR-0054). In the database, because the server sleeps and forgets,
and because two servers run side by side during a deploy: whoever counts an event holds the row
meanwhile, so nothing is counted or pushed twice.

It borrows the run store's few connections, so each call gives up within seconds; where the database
has fallen silent, once the store's connections are dropped for it (`run.postgres_store`).
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC
from typing import Any

from psycopg import Connection
from psycopg_pool import ConnectionPool

from worlds_into_games.alerts.kinds import AlertKind, Push, Tally, decide

__all__ = ["AlertLedger"]

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS alerts (
    kind text PRIMARY KEY,
    total bigint NOT NULL DEFAULT 0,
    day date,
    today integer NOT NULL DEFAULT 0,
    pushes integer NOT NULL DEFAULT 0,
    pushed_at timestamptz
)
"""

# Seconds to wait for a connection, and for each statement, its wait for the row included.
_WAIT_S = 2.0
_LIMIT = "SET LOCAL statement_timeout = '2s'"

_ADD_ROW = "INSERT INTO alerts (kind) VALUES (%s) ON CONFLICT DO NOTHING"
_TAKE_ROW = "SELECT total, day, today, pushes, pushed_at FROM alerts WHERE kind = %s FOR UPDATE"
_KEEP_ROW = """
UPDATE alerts SET total = %s, day = %s, today = %s, pushes = %s, pushed_at = %s WHERE kind = %s
"""
_CLEAR = "UPDATE alerts SET total = 0 WHERE kind = %s AND total <> 0"


class AlertLedger:
    """The alerts' rows, over the run store's `pool`. Its calls block, so they belong in a worker
    thread."""

    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    def create_missing(self) -> None:
        """The table, where it is missing; the run store has made the schema."""
        with self._briefly() as connection:
            connection.execute(_CREATE_TABLE)

    def record(self, kind: AlertKind) -> Push | None:
        """Count one more `kind`, and say whether the owner is told."""
        with self._briefly() as connection:
            connection.execute(_ADD_ROW, (kind.value,))
            row = connection.execute(_TAKE_ROW, (kind.value,)).fetchone()
            assert row is not None, "the row was added just now"
            # Read once the row is held: a call that waited for it must not come with a time from
            # before the push it waited for.
            clock = connection.execute("SELECT clock_timestamp()").fetchone()
            assert clock is not None
            tally, push = decide(kind, Tally(*row), clock[0].astimezone(UTC))
            connection.execute(
                _KEEP_ROW,
                (
                    tally.total,
                    tally.day,
                    tally.today,
                    tally.pushes,
                    tally.pushed_at,
                    kind.value,
                ),
            )
        return push

    def clear(self, kind: AlertKind) -> None:
        """Count `kind` from 0 again, its last push kept; writes nothing where it stands at 0."""
        with self._briefly() as connection:
            connection.execute(_CLEAR, (kind.value,))

    @contextmanager
    def _briefly(self) -> Iterator[Connection[Any]]:
        """A connection for one transaction that waits only seconds for anything."""
        with self._pool.connection(timeout=_WAIT_S) as connection:
            connection.execute(_LIMIT)
            yield connection
