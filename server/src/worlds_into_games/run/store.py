"""What keeping runs means, whichever store does it: a run is saved whole and loaded by its id
(`RunStore`), and what can go wrong with either.

Two stores do it: one file per run (`run.file_store`, development, tests and the simulator) and
one Postgres row per run (`run.postgres_store`, production; ADR-0046). A run id is a uuid4 hex;
both refuse anything else before they look it up.
"""

import re
from typing import Protocol

from pydantic import ValidationError

from worlds_into_games.run.state import RunState

__all__ = ["RunNotFound", "RunStore", "RunUnreadable", "StoreFull", "is_run_id", "parse_run"]

_UUID4_HEX = re.compile(r"[0-9a-f]{12}4[0-9a-f]{3}[89ab][0-9a-f]{15}")


class RunNotFound(LookupError):
    """No run has this id: it is not a run id, or the store holds no such run."""


class RunUnreadable(Exception):
    """A stored run no longer reads as a run."""


class StoreFull(Exception):
    """The store holds as many runs as it may, so it takes no new one. Runs it holds already can
    still be saved."""


class RunStore(Protocol):
    """Keeps runs. Both calls are synchronous and may block on a disk or a database."""

    def save(self, state: RunState) -> None:
        """Keep the run whole, in place of its last save; `StoreFull` for a new run the store has
        no room for."""
        ...

    def load(self, run_id: str) -> RunState:
        """The run as last saved; `RunNotFound` for an id that is not a run's or that the store
        does not hold, `RunUnreadable` for a stored run that no longer validates."""
        ...


def is_run_id(value: str) -> bool:
    """Whether `value` is a run id: a uuid4 as 32 lowercase hex digits."""
    return _UUID4_HEX.fullmatch(value) is not None


def parse_run(text: str, source: str) -> RunState:
    """The run a store kept as `text`; `RunUnreadable`, naming `source`, where it no longer
    validates. Whether the content still has what the run names is for whoever has that content
    to ask (`api.loaded_run`): a store knows no world."""
    try:
        return RunState.model_validate_json(text)
    except ValidationError as error:
        raise RunUnreadable(f"{source} does not read as a run: {error}") from error
