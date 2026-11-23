"""Sliding window rate limiter for API calls."""

import asyncio
import time
from collections import deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager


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
        self.request_times: deque[float] = deque() if rpm else deque()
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
        """Acquire permission to make a request. Blocks until capacity is available."""
        if self.semaphore:
            await self.semaphore.acquire()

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

    @asynccontextmanager
    async def __aenter_impl(self) -> AsyncIterator[None]:
        acquired = False
        try:
            await self.acquire()
            acquired = True
            yield
        finally:
            if acquired:
                self.release()

    async def __aenter__(self) -> "SlidingWindowLimiter":
        await self.acquire()
        return self

    async def __aexit__(self, *exc: object) -> None:
        self.release()

    def get_stats(self) -> dict[str, int | None]:
        """Get current limiter statistics for monitoring."""
        if not self.capacity:
            return {"rpm_limit": None, "current_load": 0, "available": None}

        now = time.time()
        current = sum(1 for t in self.request_times if t >= now - 60)
        return {
            "rpm_limit": self.capacity,
            "current_load": current,
            "available": self.capacity - current,
        }
