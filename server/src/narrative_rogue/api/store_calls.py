"""Calling the run store from the event loop (ADR-0047): in a worker thread, so a slow disk or
database holds up nobody else, and to its end, even when whoever asked is cancelled."""

import asyncio
from collections.abc import Callable

__all__ = ["in_thread"]


async def in_thread[**P, R](call: Callable[P, R], *args: P.args, **kwargs: P.kwargs) -> R:
    """`call`'s answer, run in a worker thread. A thread cannot be stopped: cancelled meanwhile,
    this waits until the call is over and only then lets the cancellation go on, so the caller
    does not let go of the run's hold while its save is still to be written."""
    work = asyncio.create_task(asyncio.to_thread(call, *args, **kwargs))
    try:
        return await asyncio.shield(work)
    except asyncio.CancelledError:
        await asyncio.wait({work})
        raise
