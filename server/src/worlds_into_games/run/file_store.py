"""A run as one file: `<run id>.json` in one folder, replaced whole after every change (ADR-0016).
Development, the tests and the simulator keep their runs this way; production keeps them in
Postgres (`run.postgres_store`, ADR-0046).

A save writes `<id>.json.tmp` and `os.replace`s it over the run's file, so a crash mid-write
leaves the run as last saved. An id is checked before a path is built from it. The store creates
its folder on the first save and writes nothing before, so a test or a simulator can point it at
any folder; the app's folder is the `RUNS_DIR` setting. Files are never pruned.
"""

import os
from pathlib import Path

from worlds_into_games.run.state import RunState
from worlds_into_games.run.store import RunNotFound, is_run_id, parse_run

__all__ = ["FileRunStore"]


class FileRunStore:
    """The runs kept in one folder. `content_hash` is the hash of the content the server
    loaded; a run rolled on other content is logged as a warning when loaded."""

    def __init__(self, directory: Path, *, content_hash: str | None = None) -> None:
        self._directory = directory
        self._content_hash = content_hash

    def save(self, state: RunState) -> None:
        """Write the run whole, replacing its last save in one step."""
        self._directory.mkdir(parents=True, exist_ok=True)
        path = self._path(state.id)
        temporary = path.with_name(f"{path.name}.tmp")
        try:
            temporary.write_text(state.model_dump_json(), encoding="utf-8")
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)

    def load(self, run_id: str) -> RunState:
        if not is_run_id(run_id):
            raise RunNotFound(run_id)
        path = self._path(run_id)
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            raise RunNotFound(run_id) from None
        return parse_run(text, str(path), self._content_hash)

    def _path(self, run_id: str) -> Path:
        return self._directory / f"{run_id}.json"
