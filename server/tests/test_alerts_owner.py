"""Sending the owner's alerts, on a ledger and an ntfy of the test's own: what is posted, what is
tried again, and that no trouble with either reaches the caller, the shutdown or the log's readers.
Nothing here can reach ntfy.sh: every client is built on a transport that answers itself."""

import asyncio
import io
import json
import logging
import time
from collections.abc import Callable, Iterator
from contextlib import redirect_stderr

import httpx
import pytest

from worlds_into_games.alerts import owner as owner_module
from worlds_into_games.alerts.kinds import AlertKind, Push
from worlds_into_games.alerts.owner import NO_ALERTS, OwnerAlerts
from worlds_into_games.logging import setup_logging

TOPIC = "topic-nobody-may-read"
TOKEN = "token-nobody-may-read"
PUSH = Push(title="Someone is playing", message="3 so far", priority=2, tag="tada")

Answer = Callable[[httpx.Request], httpx.Response]


class Ledger:
    """Answers each record with `push`, after `before` has run."""

    def __init__(self, push: Push | None = PUSH, before: Callable[[], object] = lambda: None):
        self.push = push
        self.before = before
        self.calls: list[tuple[str, AlertKind]] = []

    def record(self, kind: AlertKind) -> Push | None:
        self.before()
        self.calls.append(("record", kind))
        return self.push

    def clear(self, kind: AlertKind) -> None:
        self.before()
        self.calls.append(("clear", kind))


class Ntfy:
    """Stands in for ntfy.sh: keeps each request and gives the answers in turn, the last for
    good."""

    def __init__(self, *answers: int | Exception) -> None:
        self.answers = list(answers) or [200]
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return httpx.Response(answer, text=f"{TOPIC} {TOKEN}")


def alerts_over(ledger: Ledger, ntfy: Answer, *, token: str = TOKEN) -> OwnerAlerts:
    return OwnerAlerts(
        ledger,
        url="https://ntfy.invalid",
        topic=TOPIC,
        token=token,
        transport=httpx.MockTransport(ntfy),
    )


@pytest.fixture
def written() -> Iterator[io.StringIO]:
    """All the server's log writes at DEBUG while a test runs."""
    stream = io.StringIO()
    with redirect_stderr(stream):
        setup_logging("DEBUG")
        yield stream
    setup_logging("DEBUG")


async def test_a_push_is_posted_with_the_topic_in_the_body_and_the_token_in_a_header():
    ntfy = Ntfy()
    alerts = alerts_over(Ledger(), ntfy)
    alerts.notify(AlertKind.run_played)
    await alerts.close()
    (request,) = ntfy.requests
    assert (request.method, str(request.url)) == ("POST", "https://ntfy.invalid")
    assert request.headers["authorization"] == f"Bearer {TOKEN}"
    assert json.loads(request.content) == {
        "topic": TOPIC,
        "title": "Someone is playing",
        "message": "3 so far",
        "priority": 2,
        "tags": ["tada"],
    }


async def test_a_message_that_replaces_another_says_which_and_no_token_sends_none():
    ntfy = Ntfy()
    replacing = Push(title="Runs played today: 7", message="142 in all", priority=1, tag="tada",
                     sequence_id="runs-2026-12-28")
    alerts = alerts_over(Ledger(replacing), ntfy, token="")
    alerts.notify(AlertKind.run_played)
    await alerts.close()
    (request,) = ntfy.requests
    assert json.loads(request.content)["sequence_id"] == "runs-2026-12-28"
    assert "authorization" not in request.headers


async def test_nothing_is_posted_where_the_ledger_says_so():
    ntfy, ledger = Ntfy(), Ledger(push=None)
    alerts = alerts_over(ledger, ntfy)
    alerts.notify(AlertKind.stories_failing)
    alerts.recovered(AlertKind.stories_failing)
    await alerts.close()
    assert ledger.calls == [
        ("record", AlertKind.stories_failing),
        ("clear", AlertKind.stories_failing),
    ]
    assert ntfy.requests == []


@pytest.mark.parametrize(
    ("answers", "tries", "said"),
    [
        pytest.param((503, 200), 2, None, id="a-5xx-once"),
        pytest.param((503,), 2, "HTTP 503", id="a-5xx-twice"),
        pytest.param((httpx.ReadTimeout(TOKEN), 200), 2, None, id="a-timeout-once"),
        pytest.param((httpx.ReadTimeout(TOKEN),), 2, "timed out", id="a-timeout-twice"),
        pytest.param((httpx.ConnectError(TOKEN),), 2, "ConnectError", id="no-connection"),
        pytest.param((429,), 1, "HTTP 429", id="too-many"),
        pytest.param((403,), 1, "HTTP 403", id="refused"),
        pytest.param((httpx.LocalProtocolError(TOKEN),), 1, "LocalProtocolError", id="unsendable"),
        pytest.param((RuntimeError(TOKEN),), 1, "RuntimeError", id="a-bug"),
    ],
)
async def test_a_failed_push_is_tried_once_more_where_that_can_help_and_logged_without_its_text(
    written: io.StringIO, answers: tuple[int | Exception, ...], tries: int, said: str | None
):
    ntfy = Ntfy(*answers)
    alerts = alerts_over(Ledger(), ntfy)
    alerts.notify(AlertKind.run_played)
    await alerts.close()
    assert len(ntfy.requests) == tries
    log = written.getvalue()
    if said is None:
        assert "WARNING" not in log
    else:
        assert log.count("WARNING") == 1
        assert said in log
    assert TOPIC not in log
    assert TOKEN not in log


async def test_a_token_no_header_can_hold_is_a_failed_push_and_never_shows(written: io.StringIO):
    ntfy = Ntfy()
    alerts = alerts_over(Ledger(), ntfy, token=f"{TOKEN}\u2026")
    alerts.notify(AlertKind.run_played)
    await alerts.close()
    assert ntfy.requests == []
    assert "UnicodeEncodeError" in written.getvalue()
    assert TOKEN not in written.getvalue()


async def test_a_ledger_that_fails_costs_the_alert_and_nothing_else(written: io.StringIO):
    def broken() -> None:
        raise OSError("db.invalid refused the password")

    ntfy, ledger = Ntfy(), Ledger(before=broken)
    alerts = alerts_over(ledger, ntfy)
    alerts.notify(AlertKind.run_played)
    alerts.recovered(AlertKind.stories_failing)
    await alerts.close()
    assert ntfy.requests == []
    assert written.getvalue().count("OSError") == 2
    assert "password" not in written.getvalue()


async def test_alerts_reach_the_ledger_one_at_a_time_and_in_order():
    """So they hold at most one of the few database connections."""
    inside: list[int] = []
    most: list[int] = []

    def count() -> None:
        inside.append(1)
        most.append(len(inside))
        time.sleep(0.01)
        inside.pop()

    ledger = Ledger(push=None, before=count)
    alerts = alerts_over(ledger, Ntfy())
    kinds = [AlertKind.run_played, AlertKind.runs_full, AlertKind.stories_failing] * 2
    for kind in kinds:
        alerts.notify(kind)
    await alerts.close()
    assert [kind for _, kind in ledger.calls] == kinds
    assert max(most) == 1


@pytest.mark.parametrize("stuck", ["ledger", "ntfy"])
async def test_whatever_hangs_holds_up_neither_the_caller_nor_the_shutdown_for_long(
    monkeypatch: pytest.MonkeyPatch, stuck: str
):
    monkeypatch.setattr(owner_module, "CLOSE_WITHIN_S", 0.05)

    async def hang(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(60)
        raise AssertionError("never answered")

    if stuck == "ledger":
        alerts = alerts_over(Ledger(before=lambda: time.sleep(1.5)), Ntfy())
    else:
        alerts = OwnerAlerts(Ledger(), url="https://ntfy.invalid", topic=TOPIC, token="",
                             transport=httpx.MockTransport(hang))
    began = time.monotonic()
    alerts.notify(AlertKind.run_played)
    # Far under what hangs, and wide enough for a machine that is busy with other tests.
    assert time.monotonic() - began < 0.4
    await alerts.close()
    assert time.monotonic() - began < 1.2


async def test_an_ntfy_that_never_answers_is_given_up_on(
    monkeypatch: pytest.MonkeyPatch, written: io.StringIO
):
    monkeypatch.setattr(owner_module, "POST_WITHIN_S", 0.02)

    async def hang(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(60)
        raise AssertionError("never answered")

    alerts = OwnerAlerts(Ledger(), url="https://ntfy.invalid", topic=TOPIC, token="",
                         transport=httpx.MockTransport(hang))
    alerts.notify(AlertKind.run_played)
    await alerts.close()
    assert "timed out" in written.getvalue()


async def test_no_alerts_does_nothing():
    NO_ALERTS.notify(AlertKind.run_played)
    NO_ALERTS.recovered(AlertKind.stories_failing)
    await NO_ALERTS.close()


def test_the_http_clients_own_loggers_say_nothing_below_a_warning():
    """At DEBUG, `httpcore` can log a header it could not send, with its value; `httpcore2` is the
    one that sends OpenAI's key."""
    setup_logging("DEBUG")
    for name in ("httpx", "httpcore", "httpcore2"):
        assert logging.getLogger(name).getEffectiveLevel() == logging.WARNING
