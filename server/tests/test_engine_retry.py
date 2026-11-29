"""Which provider errors a telling retries: a slow or unreachable provider is retried, an error
that will never succeed (an auth error, a bug) is not."""

import httpx
import openai
import pytest

from narrative_rogue.engine.retry import is_retryable_error

REQUEST = httpx.Request("POST", "https://api.openai.com/v1/responses")


def status_error(cls: type[openai.APIStatusError], status: int) -> openai.APIStatusError:
    response = httpx.Response(status, request=REQUEST)
    return cls(f"Error code: {status}", response=response, body=None)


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
