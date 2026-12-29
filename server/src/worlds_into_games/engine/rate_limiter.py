"""Sliding window rate limiter for API calls."""

import asyncio
import time
from collections import deque


class SlidingWindowLimiter:
    """
    Sliding window rate limiter.

    Ensures no more than `rpm` requests in any 60-second window.
    Optionally limits max concurrent requests via semaphore.

    Usage:
        limiter = SlidingWindowLimiter(rpm=100, max_concurrent=10)

        async with limiter:
            await make_api_call()
    """

    def __init__(self, rpm: int | None = None, max_concurrent: int | None = None):
        self.capacity = rpm
        self.max_concurrent = max_concurrent
        self.request_times: deque[float] = deque()
        self._lock: asyncio.Lock | None = None
        self._semaphore: asyncio.Semaphore | None = None
        self._needs_lock = rpm is not None

    @property
    def lock(self) -> asyncio.Lock | None:
        """Lazy-initialize asyncio.Lock on first access (must be inside event loop)."""
        if self._needs_lock and self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock

    @property
    def semaphore(self) -> asyncio.Semaphore | None:
        """Lazy-initialize asyncio.Semaphore on first access."""
        if self.max_concurrent is not None and self._semaphore is None:
            self._semaphore = asyncio.Semaphore(self.max_concurrent)
        return self._semaphore

    async def acquire(self) -> None:
        """Acquire permission to make a request. Blocks until capacity is available. A waiter
        cancelled while the window is full gives back the concurrent slot it took."""
        if self.semaphore:
            await self.semaphore.acquire()
        try:
            await self._wait_for_the_window()
        except BaseException:
            self.release()
            raise

    async def _wait_for_the_window(self) -> None:
        """Wait until the last 60 seconds hold fewer than `rpm` requests, then count this one."""
        if self.capacity and self.lock:
            while True:
                async with self.lock:
                    now = time.time()
                    window_start = now - 60

                    while self.request_times and self.request_times[0] < window_start:
                        self.request_times.popleft()

                    if len(self.request_times) < self.capacity:
                        self.request_times.append(time.time())
                        return

                    oldest = self.request_times[0]
                    wait_time = 60 - (now - oldest) + 0.01

                if wait_time > 0:
                    await asyncio.sleep(wait_time)

    def release(self) -> None:
        """Release concurrent slot. Rate limit slots are managed automatically."""
        if self.semaphore:
            self.semaphore.release()

    async def __aenter__(self) -> "SlidingWindowLimiter":
        await self.acquire()
        return self

    async def __aexit__(self, *exc: object) -> None:
        self.release()
