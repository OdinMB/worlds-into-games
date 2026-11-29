"""Keeping runs on disk: one JSON file per run, replaced whole, read back as it was saved."""

from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path

import pytest
from loguru import logger

from narrative_rogue.run.state import RunEnd, RunState
from narrative_rogue.run.store import RunNotFound, RunStore, RunUnreadable, is_run_id
from tests.run_support import rolled


def test_a_saved_run_loads_as_it_was_saved(tmp_path: Path):
    store = RunStore(tmp_path)
    state = rolled()
    store.save(state)
    assert store.load(state.id) == state


def test_saving_again_replaces_the_run_and_leaves_no_temp_file(tmp_path: Path):
    store = RunStore(tmp_path)
    state = rolled()
    store.save(state)
    store.save(state.model_copy(update={"position": 1}))
    assert store.load(state.id).position == 1
    assert [path.name for path in tmp_path.iterdir()] == [f"{state.id}.json"]


def test_the_store_writes_nothing_until_the_first_save(tmp_path: Path):
    folder = tmp_path / "runs"
    store = RunStore(folder)
    assert not folder.exists()
    assert store.latest_open() is None
    store.save(rolled())
    assert folder.is_dir()


@pytest.mark.parametrize(
    "run_id", ["../x", "", "ABCDEF", "0" * 32, "../../etc/passwd", "a" * 31 + "/"]
)
def test_an_id_that_is_not_a_uuid4_hex_is_not_found_before_any_path_is_built(
    tmp_path: Path, run_id: str
):
    store = RunStore(tmp_path / "never")
    assert not is_run_id(run_id)
    with pytest.raises(RunNotFound):
        store.load(run_id)
    assert not (tmp_path / "never").exists()


def test_a_path_out_of_the_folder_is_refused_even_where_a_run_file_lies(tmp_path: Path):
    outside = rolled()
    RunStore(tmp_path).save(outside)
    store = RunStore(tmp_path / "runs")
    store.save(rolled(2))
    with pytest.raises(RunNotFound):
        store.load(f"../{outside.id}")


def test_a_missing_run_is_not_found(tmp_path: Path):
    with pytest.raises(RunNotFound):
        RunStore(tmp_path).load(rolled().id)


def test_a_file_that_no_longer_validates_is_unreadable_and_named(tmp_path: Path):
    state = rolled()
    (tmp_path / f"{state.id}.json").write_text('{"id": "broken"}', encoding="utf-8")
    with pytest.raises(RunUnreadable, match=state.id):
        RunStore(tmp_path).load(state.id)


def test_the_latest_open_run_skips_ended_runs_and_picks_the_latest_created(tmp_path: Path):
    store = RunStore(tmp_path)
    old, newer, ended = rolled(1), rolled(2), rolled(3)
    newer = newer.model_copy(update={"created": old.created + timedelta(minutes=1)})
    ended = ended.model_copy(
        update={
            "created": old.created + timedelta(minutes=2),
            "ended": RunEnd(reason="arrived", at=7),
        }
    )
    for state in (old, newer, ended):
        store.save(state)
    latest = store.latest_open()
    assert latest is not None and latest.id == newer.id


@pytest.fixture
def warned() -> Iterator[list[str]]:
    """The warnings logged while a test runs, as written."""
    warnings: list[str] = []
    sink = logger.add(lambda message: warnings.append(str(message)), level="WARNING")
    try:
        yield warnings
    finally:
        logger.remove(sink)


def _other_content(warnings: list[str]) -> list[str]:
    return [warning for warning in warnings if "other content" in warning]


def test_a_run_rolled_on_other_content_loads_with_a_warning(tmp_path: Path, warned: list[str]):
    state = rolled()
    store = RunStore(tmp_path, content_hash="another-hash")
    store.save(state)
    loaded: RunState = store.load(state.id)
    assert loaded == state
    assert any(state.id in warning for warning in _other_content(warned))


def test_the_latest_open_run_warns_of_other_content_for_itself_alone(
    tmp_path: Path, warned: list[str]
):
    store = RunStore(tmp_path, content_hash="another-hash")
    first, ended, later_ended = rolled(1), rolled(2), rolled(3)
    for state in (ended, later_ended):
        store.save(state.model_copy(update={"ended": RunEnd(reason="arrived", at=7)}))
    store.save(first)
    latest = store.latest_open()
    assert latest is not None and latest.id == first.id
    (warning,) = _other_content(warned)
    assert first.id in warning
