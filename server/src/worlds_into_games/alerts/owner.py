"""The one way to alert the owner (ADR-0054). `notify` starts a task and returns, so no request
waits for an alert; whatever goes wrong with one is a line in the log, and the alert is lost.

The request to ntfy holds the topic and the token, so a failure is logged as its HTTP status, as
`timed out` or as the error's class, never with the error's text or traceback.
"""

import asyncio
from collections.abc import Coroutine
from typing import Any, Protocol

import httpx
from loguru import logger

from worlds_into_games.alerts.kinds import AlertKind, Push

__all__ = ["NO_ALERTS", "Alerts", "Ledger", "OwnerAlerts"]

# Seconds one try to reach ntfy may take, and seconds a shutdown waits for alerts under way.
POST_WITHIN_S = 5.0
CLOSE_WITHIN_S = 5.0


class Alerts(Protocol):
    """What a route or a telling can tell the owner. Called on the event loop; nothing here
    raises or waits."""

    def notify(self, kind: AlertKind) -> None:
        """One more `kind` happened."""
        ...

    def recovered(self, kind: AlertKind) -> None:
        """What `kind` counts in a row has ended."""
        ...

    async def close(self) -> None:
        """Give the alerts under way a few seconds, then stop."""
        ...


class Ledger(Protocol):
    """Where alerts are counted (`alerts.ledger.AlertLedger`); its calls block."""

    def record(self, kind: AlertKind) -> Push | None: ...

    def clear(self, kind: AlertKind) -> None: ...


class _NoAlerts:
    """Tells nobody: in development, in tests, in the harness, and without a topic."""

    def notify(self, kind: AlertKind) -> None:
        pass

    def recovered(self, kind: AlertKind) -> None:
        pass

    async def close(self) -> None:
        pass


NO_ALERTS: Alerts = _NoAlerts()


class OwnerAlerts:
    """Counts each alert in `ledger` and posts what it answers to `topic` on the ntfy server at
    `url`, with `token` where there is one. A test passes its own `transport`."""

    def __init__(
        self,
        ledger: Ledger,
        *,
        url: str,
        topic: str,
        token: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._ledger = ledger
        self._url = url
        self._topic = topic
        self._token = token
        self._client = httpx.AsyncClient(transport=transport, timeout=POST_WITHIN_S)
        # The loop itself keeps no hold on a task, so one nobody else holds can vanish midway.
        self._tasks: set[asyncio.Task[None]] = set()
        # One at a time in the ledger, so that alerts hold at most one of the few database
        # connections, and in the order they came.
        self._turn = asyncio.Lock()

    def notify(self, kind: AlertKind) -> None:
        self._start(self._record(kind))

    def recovered(self, kind: AlertKind) -> None:
        self._start(self._clear(kind))

    async def close(self) -> None:
        if self._tasks:
            _, late = await asyncio.wait(self._tasks, timeout=CLOSE_WITHIN_S)
            for task in late:
                task.cancel()
            if late:
                logger.warning("{} owner alert(s) were cut off by the shutdown", len(late))
                await asyncio.gather(*late, return_exceptions=True)
        await self._client.aclose()

    def _start(self, work: Coroutine[Any, Any, None]) -> None:
        task = asyncio.create_task(work, name="owner alert")
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    # The ledger is called by `asyncio.to_thread` and not by `store_calls.in_thread`, which would
    # wait for a call that hangs when the shutdown cancels it.

    async def _record(self, kind: AlertKind) -> None:
        try:
            async with self._turn:
                push = await asyncio.to_thread(self._ledger.record, kind)
        except Exception as error:
            logger.warning("The owner alert {} was not counted: {}", kind, type(error).__name__)
            return
        if push is not None:
            await self._send(kind, push)

    async def _clear(self, kind: AlertKind) -> None:
        try:
            async with self._turn:
                await asyncio.to_thread(self._ledger.clear, kind)
        except Exception as error:
            logger.warning(
                "The owner alert {} was not set back: {}", kind, type(error).__name__
            )

    async def _send(self, kind: AlertKind, push: Push) -> None:
        """Post the push, once more where the first try may just have been unlucky."""
        failure, again = await self._post(push)
        if failure and again:
            failure, _ = await self._post(push)
        if failure:
            logger.warning("The owner alert {} was not sent: {}", kind, failure)

    async def _post(self, push: Push) -> tuple[str | None, bool]:
        """What went wrong, if anything, and whether a second try can help: after a timeout, a
        connection that broke or an error of the server's, never after a refusal, which each try
        would only make worse."""
        body: dict[str, object] = {
            "topic": self._topic,
            "title": push.title,
            "message": push.message,
            "priority": push.priority,
            "tags": [push.tag],
        }
        if push.sequence_id is not None:
            body["sequence_id"] = push.sequence_id
        try:
            headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
            async with asyncio.timeout(POST_WITHIN_S):
                response = await self._client.post(self._url, json=body, headers=headers)
        except (TimeoutError, httpx.TimeoutException):
            return "timed out", True
        except (httpx.NetworkError, httpx.RemoteProtocolError) as error:
            return type(error).__name__, True
        except Exception as error:
            return type(error).__name__, False
        if response.is_success:
            return None, False
        return f"HTTP {response.status_code}", response.is_server_error
