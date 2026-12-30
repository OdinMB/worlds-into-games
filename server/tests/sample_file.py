"""The file of sample answers the client's type check reads (`client/src/testing/serverSamples.ts`):
which of the answers `api_samples` plays for go into it, and how they are written. The client's
types in `client/src/api/types.ts` are kept by hand, and a sample that no longer fits them fails
`npm run client:typecheck`."""

import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel

from tests.shape_cover import cases_of
from worlds_into_games.api.views import PastView, RunView
from worlds_into_games.api.views.telling import (
    BeatView,
    StepEndView,
    StepView,
    ToldView,
    UntoldView,
)

__all__ = ["EVENTS", "Samples"]

# Every event of a telling, with the model of its data; `retold` has none.
EVENTS: dict[str, type[BaseModel] | None] = {
    "step": StepView,
    "beat": BeatView,
    "step-end": StepEndView,
    "retold": None,
    "told": ToldView,
    "untold": UntoldView,
}

_HEAD = """\
// Generated: what the server answers, held to the types the client keeps by hand (../api/types.ts).
// Never edit it: server/tests/test_api_samples.py says when it is behind and how to write it. Where
// a sample does not fit its type, the type is behind the server.

import type {
  ExchangeRequest,
  NewRunRequest,
  PastView,
  RestActionRequest,
  RunView,
  SetOutRequest,
  TellingEvent,
} from '../api/types'

/** The shapes `problemsOf` in ../api/client.ts reads. */
type Refusal = { problems: string[] } | { detail: string | Invalid[] }
type Invalid = { msg: string } & Record<string, unknown>
"""


# The type each list of samples is held to, by the name it is exported under.
_TYPES = {
    "runs": "RunView",
    "tellingEvents": "TellingEvent",
    "pasts": "PastView",
    "refusals": "Refusal",
    "newRuns": "NewRunRequest",
    "setOuts": "SetOutRequest",
    "restActions": "RestActionRequest",
    "exchanges": "ExchangeRequest",
}


@dataclass
class Samples:
    """What was asked and answered, each with the list it belongs to and the cases it shows."""

    seen: list[tuple[str, set[str], Any]] = field(default_factory=list)

    def add(self, name: str, cases: set[str], sample: Any) -> None:
        self.seen.append((name, cases, sample))

    def missing(self) -> set[str]:
        """The cases the routes' answers have and none of these shows."""
        models = (RunView, PastView, *(model for model in EVENTS.values() if model))
        wanted = {f"event: {name}" for name in EVENTS}.union(*map(cases_of, models))
        return wanted.difference(*(cases for _, cases, _ in self.seen))

    def typescript(self) -> str:
        chosen: dict[str, list[Any]] = {name: [] for name in _TYPES}
        for name, sample in self._fewest():
            chosen[name].append(sample)
        parts = [
            f"export const {name} = {json.dumps(samples, ensure_ascii=False, indent=2)} "
            f"satisfies {_TYPES[name]}[]\n"
            for name, samples in chosen.items()
        ]
        return "\n".join([_HEAD, *parts])

    def _fewest(self) -> Iterator[tuple[str, Any]]:
        """Few samples that show every case all of them do: always the one with most still to
        show, the earliest of equals."""
        left = set().union(*(cases for _, cases, _ in self.seen))
        while left:
            name, cases, sample = max(self.seen, key=lambda each: len(each[1] & left))
            left -= cases
            yield name, sample
