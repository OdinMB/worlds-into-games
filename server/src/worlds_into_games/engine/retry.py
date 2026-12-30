"""Application-level retry with exponential backoff, and the longer pause a provider's
Retry-After asks for (`pause_before_retry`)."""

import asyncio
import email.utils
import math
import time
from collections.abc import Awaitable, Callable

from loguru import logger

# Error classes, here or among their bases, of a provider that is slow or unreachable: the
# standard library's, the OpenAI SDK's and httpx's, named so this module imports neither, and the
# Claude Code CLI's under ARBITER=haiku (development only: a hiccup of `claude -p`, or its
# backstop timeout, is retried like a transport error).
_TRANSIENT_CLASSES = frozenset(
    {
        "TimeoutError",
        "ConnectionError",
        "APITimeoutError",
        "APIConnectionError",
        "TimeoutException",
        "NetworkError",
        "ClaudeCliError",
    }
)

# HTTP statuses below 500 worth another try: a request timeout, a conflict, a rate limit.
_RETRYABLE_STATUSES = frozenset({408, 409, 429})

# The longest a provider's Retry-After may stretch one pause before a retry, in seconds. A telling
# pauses at most twice between its three attempts, so this adds at most a minute to its worst
# case; the OpenAI SDK, while its own retries were on, honoured up to two minutes (ADR-0040).
RETRY_AFTER_CEILING_S = 30.0


def is_retryable_error(error: Exception) -> bool:
    """
    Determine if an error should trigger a retry.

    A provider that says whether to retry is obeyed first, as the OpenAI SDK's `_should_retry`
    does: `x-should-retry: false` on the error's response means no retry (an exhausted quota's
    429 says so, and the telling ends at once instead of spending its attempts), `true` a retry.
    Otherwise returns False for auth errors (401/403) which will never succeed on retry, and True
    for rate limits, timeouts, server errors, and transient failures, read from the error's HTTP
    status, its class or a base class, or its text: an SDK's timeout need not say "timeout"
    (OpenAI's says "Request timed out."). The statuses retried are the ones the OpenAI SDK
    retried itself before its retries were turned off (408, 409, 429 and 5xx; ADR-0040).

    A server error OpenAI reports inside a stream it had accepted carries no status and need not
    say anything transient; LangChain marks it `is_retryable`. Only its True counts: False is
    every LangChain model error's default, so it says nothing, and the reading goes on.
    """
    said = _should_retry_header(error)
    if said is not None:
        return said
    if getattr(error, "is_retryable", None) is True:
        return True
    status = getattr(error, "status_code", None)
    if isinstance(status, int):
        return status in _RETRYABLE_STATUSES or status >= 500
    if any(cls.__name__ in _TRANSIENT_CLASSES for cls in type(error).__mro__):
        return True

    error_str = str(error).lower()

    non_retryable = ["401", "403", "unauthorized", "forbidden", "invalid api key"]
    for pattern in non_retryable:
        if pattern in error_str:
            return False

    retryable = [
        "rate limit", "too many requests", "429",
        "502", "503", "504",
        "timeout", "connection", "temporary",
        # OpenAI's codes for a full server, which LangChain leaves unmarked inside a stream.
        "overloaded", "slow_down",
    ]
    return any(pattern in error_str for pattern in retryable)


def _should_retry_header(error: BaseException) -> bool | None:
    """What `x-should-retry` on `error`'s response says: True for "true", False for "false",
    None without the header or with any other value."""
    headers = getattr(getattr(error, "response", None), "headers", None)
    if headers is None:
        return None
    return {"true": True, "false": False}.get(headers.get("x-should-retry"))


def pause_before_retry(
    error: BaseException, fixed_s: float, *, ceiling_s: float = RETRY_AFTER_CEILING_S
) -> float:
    """The pause before retrying after `error`: `fixed_s`, or as long as the provider's
    Retry-After asks where that is longer, never stretched past `ceiling_s` (ADR-0040).
    An error without a readable Retry-After keeps `fixed_s`."""
    asked = _retry_after_s(error)
    # Only a positive, finite wait counts, as in the SDK's `_calculate_retry_timeout`.
    if asked is None or not math.isfinite(asked) or asked <= 0:
        return fixed_s
    return max(fixed_s, min(asked, ceiling_s))


def _retry_after_s(error: BaseException) -> float | None:
    """The seconds the Retry-After on `error`'s response asks for, or None without one, read as
    the OpenAI SDK's `_parse_retry_after_header` reads it: `retry-after-ms`, then `retry-after`
    as a number (the first that reads as one decides), then `retry-after` as an HTTP date."""
    headers = getattr(getattr(error, "response", None), "headers", None)
    if headers is None:
        return None
    for header, divisor in (("retry-after-ms", 1000), ("retry-after", 1)):
        value = headers.get(header)
        if value is None:
            continue
        try:
            return float(value) / divisor
        except ValueError:
            continue
    try:
        date = email.utils.parsedate_tz(headers.get("retry-after"))
        if date is None:
            return None
        return float(email.utils.mktime_tz(date) - time.time())
    except (TypeError, ValueError, OverflowError, OSError):
        return None


async def retry_with_backoff[T](
    func: Callable[[], Awaitable[T]],
    *,
    max_attempts: int = 3,
    base_delay: float = 1.0,
    timeout: float | None = None,
    operation_name: str = "operation",
) -> T:
    """
    Execute an async function with exponential backoff retry.

    Args:
        func: Zero-arg async callable to execute (use functools.partial or a lambda).
        max_attempts: Maximum number of attempts, the first included.
        base_delay: Base delay in seconds (doubles each retry); an error whose Retry-After asks
            for longer waits that long, up to `RETRY_AFTER_CEILING_S`.
        timeout: Optional per-attempt timeout in seconds.
        operation_name: Label for log messages.

    Returns:
        Result from successful execution.

    Raises:
        The last attempt's exception, or the first one not worth another attempt.
    """
    last_exception: Exception | None = None

    for attempt in range(max_attempts):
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
            if attempt < max_attempts - 1:
                delay = base_delay * (2 ** attempt)
                logger.warning(
                    "{} timeout (attempt {}), retrying in {:.1f}s",
                    operation_name, attempt + 1, delay,
                )
                await asyncio.sleep(delay)
            else:
                logger.error("{} failed after {} attempts: timeout", operation_name, max_attempts)
                raise

        except Exception as e:
            last_exception = e
            retryable = is_retryable_error(e)

            if retryable and attempt < max_attempts - 1:
                delay = pause_before_retry(e, base_delay * (2 ** attempt))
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
