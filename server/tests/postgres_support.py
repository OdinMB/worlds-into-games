"""The database of the run store's tests: which one they may use, and a schema of its own for each
test. The `own_schema` fixture that makes and drops it is in `conftest.py`."""

from dataclasses import dataclass
from typing import Any, LiteralString

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict

from worlds_into_games.run.postgres_store import PostgresRunStore


def database_for_tests(url: str | None) -> str:
    """The address the Postgres tests may use. Unset skips them; a database whose name does not
    end in `_test` fails them, since they create and drop schemas and one could be a real one."""
    if not url:
        pytest.skip("TEST_DATABASE_URL is unset: docker compose up -d starts the tests' database")
    try:
        name = conninfo_to_dict(url).get("dbname")
    except psycopg.ProgrammingError:
        name = None
    if not str(name or "").endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must name a database whose name ends in _test")
    return url


@dataclass(frozen=True)
class OwnSchema:
    """One test's schema in the tests' database, which the store under test creates."""

    url: str
    name: str

    def store(self, **options: Any) -> PostgresRunStore:
        return PostgresRunStore(self.url, schema=self.name, pool_size=2, **options)

    def execute(self, statement: LiteralString, *params: object) -> list[tuple[Any, ...]]:
        """Run one statement on the schema's tables, past the store; its rows, if it returns
        any."""
        options = f"-csearch_path={self.name}"
        with psycopg.connect(self.url, options=options, autocommit=True) as connection:
            cursor = connection.execute(statement, params)
            return cursor.fetchall() if cursor.description else []

    def drop(self) -> None:
        with psycopg.connect(self.url, autocommit=True) as connection:
            connection.execute(
                sql.SQL("DROP SCHEMA IF EXISTS {} CASCADE").format(sql.Identifier(self.name))
            )
