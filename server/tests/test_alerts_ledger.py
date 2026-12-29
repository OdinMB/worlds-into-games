"""The table of the owner's alerts, on the tests' local Postgres: its counts outlast the server, and
two servers never push the same thing twice."""

import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import psycopg
import pytest

from tests.postgres_support import OwnSchema
from worlds_into_games.alerts.kinds import AlertKind
from worlds_into_games.alerts.ledger import AlertLedger
from worlds_into_games.run.postgres_store import PostgresRunStore


@pytest.fixture
def store(own_schema: OwnSchema) -> Iterator[PostgresRunStore]:
    with own_schema.store() as opened:
        yield opened


@pytest.fixture
def ledger(store: PostgresRunStore) -> AlertLedger:
    made = AlertLedger(store.pool)
    made.create_missing()
    return made


def rows(schema: OwnSchema) -> dict[str, tuple[int, int, int]]:
    """Each kind's total, today's count and today's pushes."""
    found = schema.execute("SELECT kind, total, today, pushes FROM alerts")
    return {kind: (total, today, pushes) for kind, total, today, pushes in found}


def test_what_was_counted_outlasts_the_server(own_schema: OwnSchema, ledger: AlertLedger):
    first = ledger.record(AlertKind.run_started)
    assert first is not None and first.message == "1 so far"
    with own_schema.store() as reopened:
        later = AlertLedger(reopened.pool)
        later.create_missing()
        second = later.record(AlertKind.run_started)
    assert second is not None and second.message == "2 so far"
    assert rows(own_schema) == {"run-started": (2, 2, 2)}


def test_a_told_story_ends_the_row_of_failures(own_schema: OwnSchema, ledger: AlertLedger):
    assert ledger.record(AlertKind.stories_failing) is None
    ledger.clear(AlertKind.stories_failing)
    assert ledger.record(AlertKind.stories_failing) is None
    assert ledger.record(AlertKind.stories_failing) is not None
    ledger.clear(AlertKind.stories_failing)
    assert rows(own_schema)["stories-failing"] == (0, 3, 1)


def test_the_day_is_the_utc_one_by_the_databases_clock(own_schema: OwnSchema, ledger: AlertLedger):
    own_schema.execute(
        "INSERT INTO alerts (kind, total, day, today, pushes, pushed_at) VALUES"
        " ('run-started', 40, (now() AT TIME ZONE 'UTC')::date - 1, 30, 24, now())"
    )
    assert ledger.record(AlertKind.run_started) is None
    ((day_is_today, today, pushes),) = own_schema.execute(
        "SELECT day = (now() AT TIME ZONE 'UTC')::date, today, pushes FROM alerts"
    )
    assert (day_is_today, today, pushes) == (True, 1, 0)


def _wait_for_waiting_calls(schema: OwnSchema, count: int) -> None:
    """Until `count` calls of this test wait for the row somebody else holds."""
    deadline = time.monotonic() + 1.5
    while time.monotonic() < deadline:
        ((waiting,),) = schema.execute(
            "SELECT count(*) FROM pg_stat_activity"
            " WHERE datname = current_database() AND wait_event_type = 'Lock'"
            " AND query LIKE '%%alerts%%' AND pid <> pg_backend_pid()"
        )
        if waiting >= count:
            return
        time.sleep(0.02)


def test_two_servers_that_count_the_25th_run_at_once_push_it_once(
    own_schema: OwnSchema, ledger: AlertLedger
):
    own_schema.execute(
        "INSERT INTO alerts (kind, total, day, today, pushes, pushed_at) VALUES"
        " ('run-started', 24, (now() AT TIME ZONE 'UTC')::date, 24, 0, now())"
    )
    holder = psycopg.connect(own_schema.url, options=f"-csearch_path={own_schema.name}")
    with holder, ThreadPoolExecutor(max_workers=2) as servers:
        holder.execute("SELECT 1 FROM alerts FOR UPDATE")
        calls = [servers.submit(ledger.record, AlertKind.run_started) for _ in range(2)]
        _wait_for_waiting_calls(own_schema, 2)
        holder.commit()
        pushes = [push for call in calls if (push := call.result(timeout=10)) is not None]
    assert [push.message for push in pushes] == ["25 so far"]
    assert rows(own_schema)["run-started"] == (26, 26, 1)


def test_a_row_somebody_else_keeps_is_given_up_in_seconds(
    own_schema: OwnSchema, ledger: AlertLedger
):
    ledger.record(AlertKind.runs_full)
    holder = psycopg.connect(own_schema.url, options=f"-csearch_path={own_schema.name}")
    began = datetime.now()
    with holder:
        holder.execute("SELECT 1 FROM alerts FOR UPDATE")
        with pytest.raises(psycopg.errors.QueryCanceled):
            ledger.record(AlertKind.runs_full)
    assert (datetime.now() - began).total_seconds() < 5
    assert rows(own_schema)["runs-full"] == (1, 1, 1)
