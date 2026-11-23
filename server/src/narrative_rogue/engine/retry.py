"""Application-level retry with exponential backoff."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from loguru import logger


def is_retryable_error(error: Exception) -> bool:
    """
    Determine if an error should trigger a retry.

    Returns False for auth errors (401/403) which will never succeed on retry.
    Returns True for rate limits, timeouts, server errors, and transient failures.
    """
    error_str = str(error).lower()

    non_retryable = ["401", "403", "unauthorized", "forbidden", "invalid api key"]
    for pattern in non_retryable:
        if pattern in error_str:
            return False

    retryable = [
        "rate limit", "too many requests", "429",
        "502", "503", "504",
        "timeout", "connection", "temporary",
    ]
    for pattern in retryable:
        if pattern in error_str:
            return True

    return type(error).__name__ in ("TimeoutError", "ConnectionError")


async def retry_with_backoff(
    func: Callable[..., Awaitable[Any]],
    *,
    max_retries: int = 3,
    base_delay: float = 1.0,
    timeout: float | None = None,
    operation_name: str = "operation",
) -> Any:
    """
    Execute an async function with exponential backoff retry.

    Args:
        func: Zero-arg async callable to execute (use functools.partial or a lambda).
        max_retries: Maximum number of attempts (including the first).
        base_delay: Base delay in seconds (doubles each retry).
        timeout: Optional per-attempt timeout in seconds.
        operation_name: Label for log messages.

    Returns:
        Result from successful execution.

    Raises:
        The last exception if all retries are exhausted.
    """
    last_exception: Exception | None = None

    for attempt in range(max_retries):
        try:
            if timeout:
                result = await asyncio.wait_for(func(), timeout=timeout)
            else:
                result = await func()

            if attempt > 0:
                logger.info("{} succeeded after retry (attempt {})", operation_name, attempt + 1)
            return result

        except TimeoutError as e:
            last_exception = e
            if attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                logger.warning(
                    "{} timeout (attempt {}), retrying in {:.1f}s",
                    operation_name, attempt + 1, delay,
                )
                await asyncio.sleep(delay)
            else:
                logger.error("{} failed after {} attempts: timeout", operation_name, max_retries)
                raise

        except Exception as e:
            last_exception = e
            retryable = is_retryable_error(e)

            if retryable and attempt < max_retries - 1:
                delay = base_delay * (2 ** attempt)
                logger.warning(
                    "{} error (attempt {}), retrying in {:.1f}s: {}",
                    operation_name, attempt + 1, delay, e,
                )
                await asyncio.sleep(delay)
            else:
                logger.error(
                    "{} failed after {} attempts: {} (retryable={})",
                    operation_name, attempt + 1, e, retryable,
                )
                raise

    if last_exception:
        raise last_exception

    raise RuntimeError("retry_with_backoff exited unexpectedly")  # pragma: no cover
