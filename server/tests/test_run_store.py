"""Keeping runs: what holds for both stores, each contract test run on files and on Postgres, and
what holds for files alone. Postgres alone is `test_run_postgres_store.py`."""

import json
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.postgres_support import OwnSchema
from tests.run_support import rolled
from worlds_into_games.run.file_store import FileRunStore
from worlds_into_games.run.store import RunNotFound, RunStore, RunUnreadable, is_run_id


@dataclass(frozen=True)
class Kept:
    """One kind of store, and what it holds of a run: read as text, and overwritten, past it."""

    store: RunStore
    text: Callable[[str], str]
    overwrite: Callable[[str, str], object]


def _kept_in_files(folder: Path) -> Kept:
    def path(run_id: str) -> Path:
        return folder / f"{run_id}.json"

    return Kept(
        FileRunStore(folder),
        lambda run_id: path(run_id).read_text(encoding="utf-8"),
        lambda run_id, text: path(run_id).write_text(text, encoding="utf-8"),
    )


def _kept_in_postgres(schema: OwnSchema, store: RunStore) -> Kept:
    return Kept(
        store,
        lambda run_id: schema.execute("SELECT state::text FROM runs WHERE id = %s", run_id)[0][0],
        lambda run_id, text: schema.execute(
            "UPDATE runs SET state = %s::json WHERE id = %s", text, run_id
        ),
    )


@pytest.fixture(params=["files", "postgres"])
def kept(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Kept]:
    if request.param == "files":
        yield _kept_in_files(tmp_path)
        return
    schema: OwnSchema = request.getfixturevalue("own_schema")
    with schema.store() as store:
        yield _kept_in_postgres(schema, store)


@pytest.fixture
def store(kept: Kept) -> RunStore:
    return kept.store


# --- both stores ---------------------------------------------------------------------------------


def test_a_saved_run_loads_as_it_was_saved(store: RunStore):
    state = rolled()
    store.save(state)
    store.save(rolled(2))
    assert store.load(state.id) == state


def test_saving_again_replaces_the_run(store: RunStore):
    state = rolled()
    store.save(state)
    store.save(state.model_copy(update={"position": 1}))
    assert store.load(state.id).position == 1


def test_a_missing_run_is_not_found(store: RunStore):
    store.save(rolled(2))
    with pytest.raises(RunNotFound):
        store.load(rolled().id)


@pytest.mark.parametrize("run_id", ["../x", "", "ABCDEF", "0" * 32, "a" * 31 + "/", "a\x00b"])
def test_an_id_that_is_not_a_uuid4_hex_is_not_found(store: RunStore, run_id: str):
    assert not is_run_id(run_id)
    with pytest.raises(RunNotFound):
        store.load(run_id)


def test_a_stored_run_that_no_longer_validates_is_unreadable_and_named(
    kept: Kept, store: RunStore
):
    state = rolled()
    store.save(state)
    kept.overwrite(state.id, '{"id": "broken"}')
    with pytest.raises(RunUnreadable, match=state.id):
        store.load(state.id)


def test_a_run_of_salt_caravan_is_stored_without_its_world_and_read_back_as_its(kept: Kept):
    """As runs were stored before they named their world: those load, and a server from before
    then, which refuses a field it does not know, can still read today's (ADR-0064)."""
    state = rolled()
    assert state.world == "salt_caravan"
    kept.store.save(state)
    assert "world" not in json.loads(kept.text(state.id))
    assert kept.store.load(state.id) == state


def test_a_run_of_another_world_is_stored_with_it(kept: Kept):
    state = rolled().model_copy(update={"world": "night_ferry"})
    kept.store.save(state)
    assert json.loads(kept.text(state.id))["world"] == "night_ferry"
    assert kept.store.load(state.id) == state


# --- files alone ---------------------------------------------------------------------------------


def test_a_save_leaves_the_run_file_and_no_temp_file(tmp_path: Path):
    store = FileRunStore(tmp_path)
    state = rolled()
    store.save(state)
    store.save(state)
    assert [path.name for path in tmp_path.iterdir()] == [f"{state.id}.json"]


def test_the_file_store_writes_nothing_until_the_first_save(tmp_path: Path):
    folder = tmp_path / "runs"
    store = FileRunStore(folder)
    with pytest.raises(RunNotFound):
        store.load(rolled().id)
    assert not folder.exists()
    store.save(rolled())
    assert folder.is_dir()


def test_a_path_out_of_the_folder_is_refused_even_where_a_run_file_lies(tmp_path: Path):
    outside = rolled()
    FileRunStore(tmp_path).save(outside)
    store = FileRunStore(tmp_path / "runs")
    store.save(rolled(2))
    with pytest.raises(RunNotFound):
        store.load(f"../{outside.id}")
