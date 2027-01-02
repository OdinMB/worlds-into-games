"""What holds for runs kept in Postgres alone: they outlast the server, are deleted once untouched
for 90 days, or for one without a finished encounter, and are capped in number; a store that cannot
open leaves nothing running; and the database's address never reaches an error or the log. The
contract both stores share is `test_run_store.py`."""

import socket
import threading
import traceback
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from tests.arbiter_support import episode_data, make_episode
from tests.postgres_support import OwnSchema, database_for_tests
from tests.run_support import rolled
from worlds_into_games.run.postgres_store import PostgresRunStore
from worlds_into_games.run.state import RunState, SetOut, Spend, ThresholdRecord
from worlds_into_games.run.store import RunNotFound, StoreFull

# --- keeping runs --------------------------------------------------------------------------------


def _saved_days_ago(schema: OwnSchema, state: RunState, days: int) -> None:
    schema.execute(
        "UPDATE runs SET saved_at = now() - make_interval(days => %s) WHERE id = %s",
        days,
        state.id,
    )


def _holding_a_line(line: str) -> RunState:
    """A run whose one crossing's episode has `line` as a beat."""
    data = episode_data()
    data["turns"][0]["beats"][0]["line"] = line
    state = rolled()
    record = ThresholdRecord(
        index=0,
        challenge=state.road[0].challenge,
        rest=None,
        set_out=SetOut(forward=()),
        hook=None,
        hook_subject=None,
        episode=type(make_episode()).model_validate(data),
        consequences=(),
        members_lost=(),
        items_gone=(),
        items_gained=(),
        attempts=1,
        spend=Spend(),
    )
    return state.model_copy(update={"position": 1, "history": (record,)})


def test_a_run_outlasts_the_server_that_saved_it(own_schema: OwnSchema):
    state = rolled()
    with own_schema.store() as store:
        store.save(state)
    with own_schema.store() as reopened:
        assert reopened.load(state.id) == state


# A line that reads like a run without a crossing, and one the database cannot unescape.
@pytest.mark.parametrize("line", ['He reads out: "history":[]', "He hums\x00 the dune's note."])
def test_opening_deletes_the_runs_with_a_told_encounter_after_90_days(
    own_schema: OwnSchema, line: str
):
    old, recent = _holding_a_line(line), _holding_a_line(line)
    with own_schema.store() as store:
        store.save(old)
        store.save(recent)
    _saved_days_ago(own_schema, old, 91)
    _saved_days_ago(own_schema, recent, 89)
    with own_schema.store() as reopened:
        assert reopened.load(recent.id) == recent
        with pytest.raises(RunNotFound):
            reopened.load(old.id)


def test_opening_deletes_the_runs_that_finished_no_encounter_after_a_day(own_schema: OwnSchema):
    old, recent = rolled(), rolled()
    with own_schema.store() as store:
        store.save(old)
        store.save(recent)
    _saved_days_ago(own_schema, old, 2)
    with own_schema.store() as reopened:
        assert reopened.load(recent.id) == recent
        with pytest.raises(RunNotFound):
            reopened.load(old.id)


def test_a_save_counts_as_a_touch(own_schema: OwnSchema):
    state = rolled()
    with own_schema.store() as store:
        store.save(state)
        _saved_days_ago(own_schema, state, 91)
        store.save(state)
    with own_schema.store() as reopened:
        assert reopened.load(state.id) == state


def test_a_told_line_holding_a_null_character_is_kept(own_schema: OwnSchema):
    """A model can write one, and the telling is paid for by the time it is saved."""
    state = _holding_a_line("He hums\x00 the dune's note.")
    with own_schema.store() as store:
        store.save(state)
        assert store.load(state.id) == state


def test_a_full_store_refuses_a_new_run_and_goes_on_saving_those_it_holds(own_schema: OwnSchema):
    first, second, third = rolled(), rolled(), rolled()
    with own_schema.store(max_runs=2) as store:
        store.save(first)
        store.save(second)
        with pytest.raises(StoreFull):
            store.save(third)
        with pytest.raises(RunNotFound):
            store.load(third.id)
        store.save(first.model_copy(update={"position": 1}))
        assert store.load(first.id).position == 1

        own_schema.execute("DELETE FROM runs WHERE id = %s", second.id)
        store.save(third)
        assert store.load(third.id) == third


def test_a_save_the_database_never_finishes_is_given_up(own_schema: OwnSchema):
    """The run is locked for as long as its save runs, so one that never ends would lock it for
    good. Here somebody else holds the table."""
    state = rolled()
    with own_schema.store(call_timeout=0.5) as store:
        store.save(state)
        with psycopg.connect(own_schema.url) as other:
            table = sql.Identifier(own_schema.name, "runs")
            other.execute(sql.SQL("LOCK TABLE {}").format(table))
            with pytest.raises(psycopg.errors.QueryCanceled):
                store.save(state)
        store.save(state)


def test_a_login_that_may_only_use_the_schema_made_for_it_can_open_the_store(
    own_schema: OwnSchema,
):
    """It owns its schema and may create none."""
    login = sql.Identifier(own_schema.name)
    state = rolled()
    with psycopg.connect(own_schema.url, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE ROLE {} LOGIN").format(login))
        try:
            admin.execute(sql.SQL("CREATE SCHEMA {} AUTHORIZATION {}").format(login, login))
            as_login = OwnSchema(
                make_conninfo(own_schema.url, user=own_schema.name), own_schema.name
            )
            with as_login.store() as store:
                store.save(state)
                assert store.load(state.id) == state
        finally:
            own_schema.drop()
            admin.execute(sql.SQL("DROP ROLE {}").format(login))


# --- a store that cannot open --------------------------------------------------------------------


def _port_nobody_listens_on() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def test_a_database_that_cannot_be_reached_stops_the_start_and_leaves_nothing_running(
    caplog: pytest.LogCaptureFixture,
):
    password = f"pw-{uuid4().hex}"
    address = make_conninfo(
        host="127.0.0.1", port=_port_nobody_listens_on(), user="nobody", password=password
    )
    store = PostgresRunStore(address, schema="unused", pool_size=2, open_timeout=0.5)
    before = set(threading.enumerate())
    with pytest.raises(psycopg.OperationalError) as refused, store:
        pass
    assert set(threading.enumerate()) <= before
    said = "".join(traceback.format_exception(refused.value)) + repr(store) + caplog.text
    assert password not in said


def test_a_step_that_fails_after_connecting_leaves_nothing_running(own_schema: OwnSchema):
    # Postgres keeps names that begin with pg_ for itself, so the schema cannot be created.
    store = PostgresRunStore(own_schema.url, schema="pg_not_ours", pool_size=2)
    before = set(threading.enumerate())
    with pytest.raises(psycopg.errors.ReservedName), store:
        pass
    assert set(threading.enumerate()) <= before


# --- the address ---------------------------------------------------------------------------------

_SECRET = "mark"


def _address(password: str) -> str:
    return f"postgresql://salt:{password}@db.invalid/runs"


@pytest.mark.parametrize(
    "address",
    [
        pytest.param(_address(f"{_SECRET}%zz"), id="percent"),
        pytest.param(_address(f"x@{_SECRET}"), id="at-sign"),
        pytest.param(_address(f"{_SECRET}/x"), id="slash"),
        pytest.param(_address(f"12/{_SECRET}"), id="digits-slash"),
        pytest.param(_SECRET, id="no-address"),
    ],
)
def test_an_address_misread_for_its_password_is_refused_without_quoting_it(address: str):
    """A password holding an unescaped `%`, `@` or `/` is refused or cut up by libpq, whose errors
    then quote a piece of it, on parsing or on connecting."""
    with pytest.raises(ValueError, match="DATABASE_URL") as refused:
        PostgresRunStore(address, schema="unused", pool_size=1)
    error: BaseException | None = refused.value
    while error is not None:
        assert _SECRET not in str(error)
        error = error.__cause__ or error.__context__


def test_libpq_quotes_the_password_of_an_address_it_cannot_parse():
    """What the refusal above guards against; without it, that test could not fail."""
    with pytest.raises(psycopg.ProgrammingError, match=_SECRET):
        conninfo_to_dict(_address(f"{_SECRET}%zz"))


# --- the tests' own database ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "address",
    [
        "postgresql://postgres@127.0.0.1:5434/worlds_into_games",
        "postgresql://postgres@127.0.0.1:5434/test_worlds_into_games",
        "postgresql://postgres@127.0.0.1:5434",
        "not an address",
    ],
)
def test_the_postgres_tests_refuse_a_database_not_named_for_tests(address: str):
    with pytest.raises(pytest.fail.Exception):
        database_for_tests(address)
