"""Which provider errors a telling retries: a slow or unreachable provider is retried, an error
that will never succeed (an auth error, a bug) is not, and a provider that says whether to retry
(`x-should-retry`) is obeyed; and how long the pause before the retry
is, when the provider's Retry-After asks for longer than the fixed pause."""

import email.utils
import time

import httpx
import httpx2
import openai
import pytest
from langchain_openai.chat_models.base import (
    OpenAIResponsesServerError,
    OpenAIStreamServerError,
)

from worlds_into_games.engine.claude_cli import ClaudeCliError
from worlds_into_games.engine.llm import LLMRefusal, StructuredOutputError
from worlds_into_games.engine.retry import (
    RETRY_AFTER_CEILING_S,
    is_retryable_error,
    pause_before_retry,
    retry_with_backoff,
)
from worlds_into_games.evals.cost import BudgetExceeded

# The OpenAI SDK's errors carry httpx2's requests and responses, which it uses in place of httpx.
REQUEST = httpx2.Request("POST", "https://api.openai.com/v1/responses")


def status_error(cls: type[openai.APIStatusError], status: int) -> openai.APIStatusError:
    response = httpx2.Response(status, request=REQUEST)
    return cls(f"Error code: {status}", response=response, body=None)


def rate_limited(headers: dict[str, str]) -> openai.RateLimitError:
    """A 429 from the provider carrying `headers`."""
    response = httpx2.Response(429, headers=headers, request=REQUEST)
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
        pytest.param(
            httpx.ReadTimeout("read timed out", request=httpx.Request("POST", "https://x.test")),
            id="httpx-timeout",
        ),
        pytest.param(httpx2.ReadTimeout("read timed out", request=REQUEST), id="httpx2-timeout"),
        pytest.param(TimeoutError(), id="timeout"),
        pytest.param(ConnectionResetError(), id="connection-reset"),
        # The Haiku stand-in's CLI: a hiccup or its own backstop timeout, whose text names none.
        pytest.param(ClaudeCliError("claude -p took over 300s"), id="claude-cli-backstop"),
        pytest.param(
            ClaudeCliError("claude -p exited 1 without a JSON result: "), id="claude-cli-hiccup"
        ),
        # A stream the provider accepted and then failed: no status, and a text that names
        # nothing transient. Only the integration's own `is_retryable` says so.
        pytest.param(
            OpenAIStreamServerError(message="The model failed.", request=REQUEST, body=None),
            id="stream-server-error",
        ),
        pytest.param(
            OpenAIResponsesServerError("The model failed."), id="responses-server-error"
        ),
        # Any other code in such a stream reaches us as a bare ValueError: only its text says.
        pytest.param(
            ValueError("server_is_overloaded: Our servers are currently overloaded."),
            id="stream-overloaded",
        ),
        pytest.param(ValueError("slow_down: Please slow down."), id="stream-slow-down"),
    ],
)
def test_a_slow_or_unreachable_provider_is_retried(error: Exception) -> None:
    assert is_retryable_error(error)


def status_error_saying(status: int, should_retry: str | None) -> openai.APIStatusError:
    """A status error whose response carries `x-should-retry` (none: no such header)."""
    headers = {} if should_retry is None else {"x-should-retry": should_retry}
    response = httpx2.Response(status, headers=headers, request=REQUEST)
    return openai.APIStatusError(f"Error code: {status}", response=response, body=None)


@pytest.mark.parametrize("status", [429, 500, 503, 408])
def test_a_provider_that_says_not_to_retry_is_not_retried(status: int) -> None:
    # An exhausted quota answers 429 and says not to retry: the telling ends at once.
    assert not is_retryable_error(status_error_saying(status, "false"))


@pytest.mark.parametrize("status", [400, 404, 422])
def test_a_provider_that_says_to_retry_is_retried(status: int) -> None:
    assert is_retryable_error(status_error_saying(status, "true"))


@pytest.mark.parametrize(("status", "retried"), [(429, True), (503, True), (400, False)])
def test_without_x_should_retry_the_status_decides(status: int, retried: bool) -> None:
    assert is_retryable_error(status_error_saying(status, None)) is retried
    assert is_retryable_error(status_error_saying(status, "maybe")) is retried


@pytest.mark.parametrize(
    "error",
    [
        pytest.param(status_error(openai.AuthenticationError, 401), id="openai-401"),
        pytest.param(status_error(openai.PermissionDeniedError, 403), id="openai-403"),
        pytest.param(status_error(openai.BadRequestError, 400), id="openai-400"),
        pytest.param(status_error(openai.NotFoundError, 404), id="openai-404"),
        pytest.param(status_error(openai.UnprocessableEntityError, 422), id="openai-422"),
        pytest.param(KeyError("a bug"), id="a-bug"),
        # What the model or the spend cap ended: another request is not this module's to make.
        pytest.param(LLMRefusal("Episode", "refusal"), id="refusal"),
        pytest.param(
            StructuredOutputError("Episode", "max_output_tokens", True), id="truncated"
        ),
        pytest.param(BudgetExceeded(1.0, 0.9, 0.2), id="spend-cap"),
    ],
)
def test_an_error_that_never_succeeds_is_not_retried(error: Exception) -> None:
    assert not is_retryable_error(error)


def test_an_integration_that_calls_an_error_final_does_not_decide() -> None:
    """False is `is_retryable`'s default on every LangChain model error, so it is no verdict: the
    status still decides."""
    error = status_error_saying(429, None)
    error.is_retryable = False  # pyright: ignore[reportAttributeAccessIssue]
    assert is_retryable_error(error)


def test_a_provider_that_says_not_to_retry_outranks_the_integration() -> None:
    error = status_error_saying(500, "false")
    error.is_retryable = True  # pyright: ignore[reportAttributeAccessIssue]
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

    result = await retry_with_backoff(rate_limited_once, max_attempts=2, base_delay=0)
    assert result == "answered"
    assert called_at[1] - called_at[0] >= 0.05
