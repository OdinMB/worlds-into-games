"""A run as one row of the Postgres table `runs`, replaced whole after every change (ADR-0046):
production's store, since the disk of its host is lost at every sleep, restart and deploy.

The store is a context manager. Opening it blocks until the database answers, so a server that
cannot reach its runs does not start; it then makes its schema and table where they are missing
and deletes the runs nobody has touched for `KEPT_DAYS`, or for `KEPT_UNPLAYED_DAYS` where the run
has no finished encounter: crawlers start many of those. A free instance starts afresh after every
sleep, so that needs no scheduler. It keeps at most `MAX_RUNS` runs, so a flood of them cannot fill
the instance the owner's other projects share.

The database's address holds its password, so it goes to the connection pool and nowhere else: no
error, log line or repr of this module quotes it.
"""

import re
from types import TracebackType
from typing import Self

import psycopg
from loguru import logger
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict
from psycopg_pool import ConnectionPool

from worlds_into_games.run.state import RunState
from worlds_into_games.run.store import RunNotFound, StoreFull, is_run_id, parse_run

__all__ = ["KEPT_DAYS", "KEPT_UNPLAYED_DAYS", "MAX_RUNS", "PostgresRunStore"]

# Days a run is kept after its last save, and one in which no encounter was ever finished. The
# privacy page promises both to players (`client/privacy/index.html`;
# `tests/test_numbers_kept_twice.py` holds them together).
KEPT_DAYS = 90
KEPT_UNPLAYED_DAYS = 1

# The most runs stored at once. Measured 2026-12-28 on Postgres 17.11 with finished 8-threshold
# runs holding real live episodes: about 19.4 KB per run on disk, 21.8 KB with only the longest
# episodes. So 5,000 runs are about 97 to 109 MB, which leaves room under the 250 MB meant for the
# table for the dead row versions about thirty saves per run leave between vacuums.
MAX_RUNS = 5_000

# Seconds: for the database to answer when the store opens; for a call to be given a connection, and
# again for its statement to finish; and for one attempt to connect.
_OPEN_TIMEOUT_S = 30.0
_CALL_TIMEOUT_S = 10.0
_CONNECT_TIMEOUT_S = 5

# A database that falls silent without closing its connections would hold a call, and the
# connection it was lent, until the operating system gives up, which can take many minutes: the
# statement's own limit is the database's to keep. So a silent connection is dropped after about 10
# seconds. Linux alone knows `tcp_user_timeout` (milliseconds), which covers what was sent and not
# acknowledged; elsewhere libpq leaves it out.
_SILENCE: dict[str, int] = {
    "keepalives_idle": 5,
    "keepalives_interval": 2,
    "keepalives_count": 3,
    "tcp_user_timeout": 10_000,
}

# `json`, not `jsonb`: `jsonb` refuses the escape `\u0000`, which a model can write, and a telling
# already paid for would then fail to save.
_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS runs (
    id text PRIMARY KEY,
    state json NOT NULL,
    saved_at timestamptz NOT NULL DEFAULT now()
)
"""

# An empty history is looked for in the text as `model_dump_json` writes it, since Postgres cannot
# look inside a state that holds the escape `\u0000`. No story can be taken for one: a quotation
# mark inside a JSON text is escaped.
_PRUNE = """
DELETE FROM runs
WHERE saved_at < now() - make_interval(days => %(kept)s)
   OR saved_at < now() - make_interval(days => %(unplayed)s)
      AND position('"history":[]' IN state::text) > 0
"""

# One statement for a new run and a stored one. CASE evaluates in order, so only a new run counts
# the table; at the ceiling it inserts no row. New runs saved at the same moment may each count
# before the other is in, and overshoot the ceiling by a few.
_SAVE = """
INSERT INTO runs (id, state)
SELECT %(id)s, %(state)s::json
WHERE CASE
    WHEN EXISTS (SELECT 1 FROM runs WHERE id = %(id)s) THEN true
    ELSE (SELECT count(*) FROM runs) < %(max_runs)s
END
ON CONFLICT (id) DO UPDATE SET state = EXCLUDED.state, saved_at = now()
"""

_LOAD = "SELECT state::text FROM runs WHERE id = %s"


class PostgresRunStore:
    """The runs kept in the table `runs` of one schema, over a pool of at most `pool_size`
    connections. Use it inside `with`, once: a closed store does not open again."""

    def __init__(
        self,
        url: str,
        *,
        schema: str,
        pool_size: int,
        max_runs: int = MAX_RUNS,
        open_timeout: float = _OPEN_TIMEOUT_S,
        call_timeout: float = _CALL_TIMEOUT_S,
    ) -> None:
        if not _reads_as_meant(url):
            raise ValueError(
                "DATABASE_URL does not read as a database address. A password in it must have its "
                "special characters percent-encoded."
            )
        self._schema = schema
        self._max_runs = max_runs
        self._open_timeout = open_timeout
        self._pool: ConnectionPool = ConnectionPool(
            url,
            min_size=1,
            max_size=pool_size,
            open=False,
            timeout=call_timeout,
            # The pause between two attempts to reconnect doubles until this time is up, and no
            # request starts a new attempt meanwhile. The library's five minutes would keep the
            # game down for up to a minute or two after the database is back.
            reconnect_timeout=_OPEN_TIMEOUT_S,
            check=ConnectionPool.check_connection,
            kwargs={
                "connect_timeout": _CONNECT_TIMEOUT_S,
                **_SILENCE,
                "options": (
                    f"-csearch_path={schema} -cstatement_timeout={round(call_timeout * 1000)}"
                ),
            },
        )

    def __enter__(self) -> Self:
        try:
            self._pool.open(wait=True, timeout=self._open_timeout)
            self._create_missing()
            self._prune()
        except BaseException:
            self._pool.close()
            raise
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        self._pool.close()

    @property
    def pool(self) -> ConnectionPool:
        """The store's connections, for the owner's alerts (`alerts.ledger`), whose table is beside
        the runs: a pool of their own would take more of the few the shared instance grants."""
        return self._pool

    def save(self, state: RunState) -> None:
        """Keep the run whole, in place of its last save, and count it as touched now."""
        values = {"id": state.id, "state": state.model_dump_json(), "max_runs": self._max_runs}
        with self._pool.connection() as connection:
            stored = connection.execute(_SAVE, values).rowcount
        if not stored:
            raise StoreFull(f"the store holds the {self._max_runs} runs it may")

    def load(self, run_id: str) -> RunState:
        if not is_run_id(run_id):
            raise RunNotFound(run_id)
        with self._pool.connection() as connection:
            row = connection.execute(_LOAD, (run_id,)).fetchone()
        if row is None:
            raise RunNotFound(run_id)
        return parse_run(row[0], f"the row of run {run_id}")

    def _create_missing(self) -> None:
        """The schema and the table, where they are missing. The schema is looked up first, since
        `CREATE SCHEMA IF NOT EXISTS` needs the right to create schemas even where it exists: a
        login that has only the schema made for it can open the store too."""
        with self._pool.connection() as connection:
            found = connection.execute(
                "SELECT 1 FROM pg_namespace WHERE nspname = %s", (self._schema,)
            ).fetchone()
            if found is None:
                connection.execute(
                    sql.SQL("CREATE SCHEMA IF NOT EXISTS {}").format(sql.Identifier(self._schema))
                )
            connection.execute(_CREATE_TABLE)

    def _prune(self) -> None:
        with self._pool.connection() as connection:
            days = {"kept": KEPT_DAYS, "unplayed": KEPT_UNPLAYED_DAYS}
            deleted = connection.execute(_PRUNE, days).rowcount
        logger.info(
            "Deleted {} run(s) untouched for {} days, or for {} without a finished encounter",
            deleted,
            KEPT_DAYS,
            KEPT_UNPLAYED_DAYS,
        )


def _reads_as_meant(url: str) -> bool:
    """Whether libpq reads `url` as an address with its password whole. An unescaped `%` in the
    password makes it unreadable, and libpq's error quotes the password. An unescaped `@` or `/`
    ends the password early, and the rest becomes the host, port or database name, which the errors
    of a failed connection quote."""
    try:
        parts = conninfo_to_dict(url)
    except psycopg.ProgrammingError:
        return False
    host, port, database = (str(parts.get(part) or "") for part in ("host", "port", "dbname"))
    return "@" not in host + database and re.fullmatch(r"[0-9,]*", port) is not None
