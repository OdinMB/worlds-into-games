"""Keeping runs: what holds for both stores, each contract test run on files and on Postgres, and
what holds for files alone. Postgres alone is `test_run_postgres_store.py`."""

from collections.abc import Callable, Iterator
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path

import pytest
from loguru import logger

from tests.postgres_support import OwnSchema
from tests.run_support import rolled
from worlds_into_games.run.file_store import FileRunStore
from worlds_into_games.run.store import RunNotFound, RunStore, RunUnreadable, is_run_id


@dataclass(frozen=True)
class Kept:
    """One kind of store: opening it on the same runs each time, for content of a given hash, and
    overwriting what it holds of a run, past the store."""

    opened: Callable[[str | None], RunStore]
    overwrite: Callable[[str, str], object]


def _kept_in_files(folder: Path) -> Kept:
    def overwrite(run_id: str, text: str) -> None:
        (folder / f"{run_id}.json").write_text(text, encoding="utf-8")

    return Kept(lambda content_hash: FileRunStore(folder, content_hash=content_hash), overwrite)


def _kept_in_postgres(schema: OwnSchema, stack: ExitStack[bool | None]) -> Kept:
    def overwrite(run_id: str, text: str) -> None:
        schema.execute("UPDATE runs SET state = %s::json WHERE id = %s", text, run_id)

    return Kept(
        lambda content_hash: stack.enter_context(schema.store(content_hash=content_hash)),
        overwrite,
    )


@pytest.fixture(params=["files", "postgres"])
def kept(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Kept]:
    if request.param == "files":
        yield _kept_in_files(tmp_path)
        return
    schema: OwnSchema = request.getfixturevalue("own_schema")
    with ExitStack() as stack:
        yield _kept_in_postgres(schema, stack)


@pytest.fixture
def store(kept: Kept) -> RunStore:
    return kept.opened(None)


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


@pytest.fixture
def warned() -> Iterator[list[str]]:
    """The warnings logged while a test runs, as written."""
    warnings: list[str] = []
    sink = logger.add(lambda message: warnings.append(str(message)), level="WARNING")
    try:
        yield warnings
    finally:
        logger.remove(sink)


def test_only_a_run_rolled_on_other_content_loads_with_a_warning(kept: Kept, warned: list[str]):
    state = rolled()
    same = kept.opened(state.content_hash)
    same.save(state)
    assert same.load(state.id) == state
    assert not any(state.id in warning for warning in warned)
    assert kept.opened("another-hash").load(state.id) == state
    assert any(state.id in warning for warning in warned)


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
