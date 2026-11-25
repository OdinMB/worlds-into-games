"""One telling's events, replayable for any listener from any point, as server-sent events.

The telling task publishes each event as it happens; a listener reads every event after the last
one it saw (none, or a reconnecting `EventSource`'s `Last-Event-ID`), then each new one, until
the feed is closed. Events are numbered from 1 and kept for the feed's life, so a reloaded page
follows the story again from its first event (ADR-0019).
"""

import asyncio
import json
from collections.abc import AsyncIterator, Mapping
from dataclasses import dataclass
from typing import Any

__all__ = ["FeedEvent", "TellingFeed", "sse"]


@dataclass(frozen=True)
class FeedEvent:
    id: int
    name: str
    payload: Mapping[str, Any]


class TellingFeed:
    def __init__(self) -> None:
        self._events: list[FeedEvent] = []
        self._closed = False
        self._changed = asyncio.Event()

    @property
    def closed(self) -> bool:
        return self._closed

    @property
    def last_id(self) -> int:
        """The number of the last event published; 0 before the first."""
        return len(self._events)

    def publish(self, name: str, payload: Mapping[str, Any]) -> FeedEvent:
        if self._closed:
            raise RuntimeError("the telling's feed is closed")
        event = FeedEvent(id=len(self._events) + 1, name=name, payload=payload)
        self._events.append(event)
        self._wake()
        return event

    def close(self) -> None:
        self._closed = True
        self._wake()

    async def listen(self, after: int = 0) -> AsyncIterator[FeedEvent]:
        """Every event after number `after`, then each new one, until the feed is closed."""
        position = max(after, 0)
        while True:
            while position < len(self._events):
                position += 1
                yield self._events[position - 1]
            if self._closed:
                return
            changed = self._changed
            await changed.wait()

    def _wake(self) -> None:
        # Wake every listener waiting on the current event, and give later waits a fresh one.
        self._changed.set()
        self._changed = asyncio.Event()


def sse(event: FeedEvent) -> str:
    """The event as a server-sent event: its id, its name and its payload as one line of JSON."""
    data = json.dumps(event.payload, ensure_ascii=False, separators=(",", ":"))
    return f"id: {event.id}\nevent: {event.name}\ndata: {data}\n\n"
