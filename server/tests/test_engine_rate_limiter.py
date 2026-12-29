"""The sliding-window limiter: a waiter cancelled while the window is full gives back the
concurrent slot it took, so the next request is not shut out for good."""

import asyncio
from types import SimpleNamespace

import pytest

from worlds_into_games.engine import rate_limiter
from worlds_into_games.engine.rate_limiter import SlidingWindowLimiter


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def time(self) -> float:
        return self.now


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    """The limiter's clock, moved by hand; asyncio's own is left alone."""
    fake = Clock()
    monkeypatch.setattr(rate_limiter, "time", SimpleNamespace(time=fake.time))
    return fake


async def test_a_waiter_cancelled_while_the_window_is_full_gives_its_slot_back(clock: Clock):
    limiter = SlidingWindowLimiter(rpm=1, max_concurrent=1)
    async with limiter:
        pass
    # The window holds its one request, so the next waiter takes the slot and sleeps.
    waiter = asyncio.create_task(limiter.acquire())
    async with asyncio.timeout(5):
        while not (limiter.semaphore and limiter.semaphore.locked()):
            await asyncio.sleep(0)
    waiter.cancel()
    with pytest.raises(asyncio.CancelledError):
        await waiter

    clock.now += 61
    async with asyncio.timeout(1):
        await limiter.acquire()
    limiter.release()


async def test_requests_beyond_the_window_wait_for_it_to_slide(clock: Clock):
    limiter = SlidingWindowLimiter(rpm=2)
    await limiter.acquire()
    await limiter.acquire()
    third = asyncio.create_task(limiter.acquire())
    await asyncio.sleep(0)
    assert not third.done()
    third.cancel()
    with pytest.raises(asyncio.CancelledError):
        await third
    clock.now += 61
    async with asyncio.timeout(1):
        await limiter.acquire()
