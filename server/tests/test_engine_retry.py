"""Which provider errors a telling retries: a slow or unreachable provider is retried, an error
that will never succeed (an auth error, a bug) is not; and how long the pause before the retry
is, when the provider's Retry-After asks for longer than the fixed pause."""

import email.utils
import time

import httpx
import openai
import pytest

from narrative_rogue.engine.retry import (
    RETRY_AFTER_CEILING_S,
    is_retryable_error,
    pause_before_retry,
    retry_with_backoff,
)

REQUEST = httpx.Request("POST", "https://api.openai.com/v1/responses")


def status_error(cls: type[openai.APIStatusError], status: int) -> openai.APIStatusError:
    response = httpx.Response(status, request=REQUEST)
    return cls(f"Error code: {status}", response=response, body=None)


def rate_limited(headers: dict[str, str]) -> openai.RateLimitError:
    """A 429 from the provider carrying `headers`."""
    response = httpx.Response(429, headers=headers, request=REQUEST)
    return openai.RateLimitError("Error code: 429", response=response, body=None)


def http_date(seconds_from_now: float) -> str:
    return email.utils.formatdate(time.time() + seconds_from_now, usegmt=True)


@pytest.mark.parametrize(
    "error",
    [
        # "Request timed out." names neither a timeout nor a connection.
        pytest.param(openai.APITimeoutError(request=REQUEST), id="openai-timeout"),
        pytest.param(openai.APIConnectionError(request=REQUEST), id="openai-connection"),
        # The statuses the OpenAI SDK retried itself before ADR-0040 turned its retries off.
        pytest.param(status_error(openai.APIStatusError, 408), id="openai-408"),
        pytest.param(status_error(openai.ConflictError, 409), id="openai-409"),
        pytest.param(status_error(openai.RateLimitError, 429), id="openai-rate-limit"),
        pytest.param(status_error(openai.InternalServerError, 500), id="openai-500"),
        pytest.param(status_error(openai.InternalServerError, 503), id="openai-503"),
        pytest.param(httpx.ReadTimeout("read timed out", request=REQUEST), id="httpx-timeout"),
        pytest.param(TimeoutError(), id="timeout"),
        pytest.param(ConnectionResetError(), id="connection-reset"),
    ],
)
def test_a_slow_or_unreachable_provider_is_retried(error: Exception) -> None:
    assert is_retryable_error(error)


@pytest.mark.parametrize(
    "error",
    [
        pytest.param(status_error(openai.AuthenticationError, 401), id="openai-401"),
        pytest.param(status_error(openai.PermissionDeniedError, 403), id="openai-403"),
        pytest.param(status_error(openai.BadRequestError, 400), id="openai-400"),
        pytest.param(status_error(openai.NotFoundError, 404), id="openai-404"),
        pytest.param(status_error(openai.UnprocessableEntityError, 422), id="openai-422"),
        pytest.param(KeyError("a bug"), id="a-bug"),
    ],
)
def test_an_error_that_never_succeeds_is_not_retried(error: Exception) -> None:
    assert not is_retryable_error(error)


# --- the pause before a retry ----------------------------------------------------------------


@pytest.mark.parametrize(
    "error",
    [
        pytest.param(ConnectionError("connection reset"), id="no-response"),
        pytest.param(openai.APITimeoutError(request=REQUEST), id="openai-timeout"),
        pytest.param(rate_limited({}), id="no-retry-after"),
    ],
)
def test_an_error_without_a_retry_after_keeps_the_fixed_pause(error: Exception) -> None:
    assert pause_before_retry(error, 1.5) == 1.5


@pytest.mark.parametrize(
    ("headers", "expected"),
    [
        pytest.param({"retry-after-ms": "2500"}, 2.5, id="milliseconds"),
        pytest.param({"retry-after": "4"}, 4.0, id="seconds"),
        pytest.param({"retry-after-ms": "1500", "retry-after": "9"}, 1.5, id="ms-decides"),
        pytest.param({"retry-after-ms": "soon", "retry-after": "4"}, 4.0, id="unreadable-ms"),
    ],
)
def test_a_retry_after_longer_than_the_fixed_pause_stretches_it(
    headers: dict[str, str], expected: float
) -> None:
    assert pause_before_retry(rate_limited(headers), 1.0) == expected


def test_a_retry_after_given_as_a_date_waits_until_then() -> None:
    pause = pause_before_retry(rate_limited({"retry-after": http_date(10)}), 1.0)
    assert 8 < pause <= 10.5


def test_a_retry_after_shorter_than_the_fixed_pause_keeps_the_fixed_pause() -> None:
    assert pause_before_retry(rate_limited({"retry-after": "0.5"}), 2.0) == 2.0


def test_a_long_retry_after_stretches_the_pause_only_up_to_the_ceiling() -> None:
    error = rate_limited({"retry-after": "600"})
    assert pause_before_retry(error, 1.0) == RETRY_AFTER_CEILING_S
    assert pause_before_retry(error, 1.0, ceiling_s=5.0) == 5.0


def test_the_ceiling_never_shortens_the_fixed_pause() -> None:
    assert pause_before_retry(rate_limited({"retry-after": "10"}), 3.0, ceiling_s=1.0) == 3.0


@pytest.mark.parametrize(
    "headers",
    [
        pytest.param({"retry-after": "soon"}, id="unreadable"),
        pytest.param({"retry-after": "0"}, id="zero"),
        pytest.param({"retry-after": "-3"}, id="negative"),
        pytest.param({"retry-after": "inf"}, id="infinite"),
        pytest.param({"retry-after": http_date(-60)}, id="date-in-the-past"),
        # The first header that reads as a number decides, even when it asks for no wait.
        pytest.param({"retry-after-ms": "0", "retry-after": "5"}, id="zero-ms-decides"),
    ],
)
def test_an_unreadable_or_non_positive_retry_after_keeps_the_fixed_pause(
    headers: dict[str, str],
) -> None:
    assert pause_before_retry(rate_limited(headers), 1.0) == 1.0


async def test_the_retry_loop_waits_as_long_as_a_retry_after_asks() -> None:
    called_at: list[float] = []

    async def rate_limited_once() -> str:
        called_at.append(time.perf_counter())
        if len(called_at) == 1:
            raise rate_limited({"retry-after-ms": "50"})
        return "answered"

    result = await retry_with_backoff(rate_limited_once, max_retries=2, base_delay=0)
    assert result == "answered"
    assert called_at[1] - called_at[0] >= 0.05
