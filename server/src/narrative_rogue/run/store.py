"""Keeping runs on disk: one JSON file per run, `<run id>.json`, replaced whole after every change
(ADR-0016).

A save writes `<id>.json.tmp` and `os.replace`s it over the run's file, so a crash mid-write
leaves the run as last saved. A run id is a uuid4 hex; anything else is refused before a path is
built from it. The store creates its folder on the first save and writes nothing before, so a
test or a simulator can point it at any folder; the app's folder is the `RUNS_DIR` setting.
`RunStore` is the one class a database store would replace.
"""

import os
import re
from pathlib import Path

from loguru import logger
from pydantic import ValidationError

from narrative_rogue.run.state import RunState

__all__ = ["RunNotFound", "RunStore", "RunUnreadable", "is_run_id"]

_UUID4_HEX = re.compile(r"[0-9a-f]{12}4[0-9a-f]{3}[89ab][0-9a-f]{15}")


class RunNotFound(LookupError):
    """No run has this id: it is not a run id, or no file holds it."""


class RunUnreadable(Exception):
    """A run's file exists but no longer reads as a run."""


def is_run_id(value: str) -> bool:
    """Whether `value` is a run id: a uuid4 as 32 lowercase hex digits."""
    return _UUID4_HEX.fullmatch(value) is not None


class RunStore:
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
        """The run as last saved; `RunNotFound` for an id that is not a run's or has no file,
        `RunUnreadable` for a file that no longer validates."""
        if not is_run_id(run_id):
            raise RunNotFound(run_id)
        state = self._read(self._path(run_id))
        self._warn_if_other_content(state)
        return state

    def latest_open(self) -> RunState | None:
        """The run not yet ended that was created last, or None. Unreadable files are skipped,
        each with a warning; of the runs read, only the one returned is checked for other
        content, so a page load logs one such warning, not one per saved run."""
        if not self._directory.is_dir():
            return None
        open_runs: list[RunState] = []
        for path in self._directory.glob("*.json"):
            if not is_run_id(path.stem):
                continue
            try:
                state = self._read(path)
            except (RunNotFound, RunUnreadable) as error:
                logger.warning("Skipping a run that cannot be read: {}", error)
                continue
            if state.ended is None:
                open_runs.append(state)
        latest = max(open_runs, key=lambda state: state.created, default=None)
        if latest is not None:
            self._warn_if_other_content(latest)
        return latest

    def _path(self, run_id: str) -> Path:
        return self._directory / f"{run_id}.json"

    def _read(self, path: Path) -> RunState:
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            raise RunNotFound(path.stem) from None
        try:
            return RunState.model_validate_json(text)
        except ValidationError as error:
            raise RunUnreadable(f"{path} does not read as a run: {error}") from error

    def _warn_if_other_content(self, state: RunState) -> None:
        if self._content_hash is not None and state.content_hash != self._content_hash:
            logger.warning(
                "Run {} was rolled on other content (hash {}, now {}); ids it names may be gone",
                state.id,
                state.content_hash,
                self._content_hash,
            )
