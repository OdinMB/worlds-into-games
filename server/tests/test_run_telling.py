"""Telling one encounter as the owner's "When the judge fails" says: what is retried, after what
pause, what ends the telling at once, what is kept, what each attempt costs, and what the
player is shown."""

import asyncio
import dataclasses
import time
from collections.abc import Sequence

import pytest

from narrative_rogue.api.stand_ins import rehearsal
from narrative_rogue.arbiter import (
    Encounter,
    Resolution,
    ShownPart,
    parts_of,
    resolve_encounter,
)
from narrative_rogue.arbiter.corrections import Correction
from narrative_rogue.engine.llm import MissingApiKeyError
from narrative_rogue.evals.fake_model import FakeArbiterChatModel
from narrative_rogue.evals.picks import PickKind, TurnExpectation
from narrative_rogue.run import telling
from narrative_rogue.run.state import Spend
from narrative_rogue.run.telling import MAX_ATTEMPTS, Told, Untold, tell
from tests.arbiter_support import dune_encounter

DUNE = dune_encounter()
NO_PAUSES = (0.0, 0.0)
_ANY = TurnExpectation.of((PickKind.good, PickKind.bad, PickKind.none), {})


def rehearsed(encounter: Encounter, attempt: int) -> FakeArbiterChatModel:
    return rehearsal(encounter, f"seed:{attempt}", pause_s=0)


def refusing(encounter: Encounter, attempt: int) -> FakeArbiterChatModel:
    return FakeArbiterChatModel(encounter=encounter, expect=(_ANY, _ANY, _ANY), fault="refusal")


class Shown:
    """A publish callback that keeps what it was given."""

    def __init__(self) -> None:
        self.parts: list[ShownPart] = []

    def __call__(self, part: ShownPart) -> None:
        self.parts.append(part)


async def _a_resolution() -> Resolution:
    return await resolve_encounter(DUNE, chat_model=rehearsed(DUNE, 0))


def invented(moved: bool) -> Correction:
    return Correction("invented_reference", "turns[0].beats[0].item", "made up", moved)


class Script:
    """Stands in for `resolve_encounter`: each call takes the next outcome, raising it if it is
    an exception and sleeping first if it is a number of seconds; records when it was called."""

    def __init__(self, outcomes: Sequence[object]) -> None:
        self.outcomes = list(outcomes)
        self.called_at: list[float] = []
        self.models: list[object] = []

    async def __call__(self, encounter: Encounter, *, chat_model: object = None) -> Resolution:
        self.called_at.append(time.perf_counter())
        self.models.append(chat_model)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, float):
            await asyncio.sleep(outcome)
            outcome = self.outcomes.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        assert isinstance(outcome, Resolution)
        return outcome


@pytest.fixture
def script(monkeypatch: pytest.MonkeyPatch):
    def install(outcomes: Sequence[object]) -> Script:
        scripted = Script(outcomes)
        monkeypatch.setattr(telling, "resolve_encounter", scripted)
        return scripted

    return install


async def test_a_kept_telling_is_told_and_its_parts_are_published_once():
    shown = Shown()
    outcome = await tell(DUNE, model_for=rehearsed, publish=shown, pauses=NO_PAUSES)
    assert isinstance(outcome, Told)
    assert outcome.attempts == 1
    assert outcome.spend.calls == 1 and outcome.spend.unreported == 0
    resolution = outcome.resolution
    assert shown.parts == list(parts_of(resolution.episode, resolution.consequences))


async def test_each_attempt_asks_the_factory_for_its_model_by_attempt_number(script):
    kept = await _a_resolution()
    scripted = script([ConnectionError("connection reset"), kept])
    seen: list[int] = []

    def factory(encounter: Encounter, attempt: int) -> FakeArbiterChatModel:
        seen.append(attempt)
        return rehearsed(encounter, attempt)

    await tell(DUNE, model_for=factory, publish=Shown(), pauses=NO_PAUSES)
    assert seen == [1, 2]
    assert len(scripted.models) == 2


async def test_without_a_factory_the_arbiter_builds_the_live_model(script):
    scripted = script([await _a_resolution()])
    await tell(DUNE, model_for=None, publish=Shown(), pauses=NO_PAUSES)
    assert scripted.models == [None]


async def test_a_transport_error_is_retried_after_its_pause(script):
    scripted = script([ConnectionError("connection reset"), await _a_resolution()])
    shown = Shown()
    outcome = await tell(DUNE, model_for=rehearsed, publish=shown, pauses=(0.05, 0.1))
    assert isinstance(outcome, Told)
    assert outcome.attempts == 2
    assert scripted.called_at[1] - scripted.called_at[0] >= 0.05
    assert outcome.spend.calls == 2 and outcome.spend.unreported == 1


@pytest.mark.parametrize(
    "error",
    [
        pytest.param(RuntimeError("Error code: 401 - unauthorized"), id="auth"),
        pytest.param(MissingApiKeyError("OPENAI_API_KEY is not set"), id="missing-key"),
        pytest.param(KeyError("a bug"), id="bug"),
    ],
)
async def test_an_error_that_never_succeeds_on_retry_ends_the_telling_at_once(script, error):
    scripted = script([error, await _a_resolution()])
    shown = Shown()
    outcome = await tell(DUNE, model_for=rehearsed, publish=shown, pauses=NO_PAUSES)
    assert isinstance(outcome, Untold)
    assert outcome.failure == "error"
    assert outcome.attempts == 1
    assert len(scripted.called_at) == 1
    assert shown.parts == []


async def test_an_arbiter_failure_is_retried_and_its_reported_cost_counts():
    attempts: list[int] = []

    def refuse_once(encounter: Encounter, attempt: int) -> FakeArbiterChatModel:
        attempts.append(attempt)
        return refusing(encounter, attempt) if attempt == 1 else rehearsed(encounter, attempt)

    outcome = await tell(DUNE, model_for=refuse_once, publish=Shown(), pauses=NO_PAUSES)
    assert isinstance(outcome, Told)
    assert attempts == [1, 2]
    assert outcome.spend == Spend(calls=2, dollars=0.0, unreported=0)


async def test_three_failures_leave_the_threshold_untold_with_every_attempts_spend():
    shown = Shown()
    outcome = await tell(DUNE, model_for=refusing, publish=shown, pauses=NO_PAUSES)
    assert isinstance(outcome, Untold)
    assert outcome.attempts == MAX_ATTEMPTS
    assert outcome.failure == "refusal"
    assert outcome.spend.calls == MAX_ATTEMPTS
    assert shown.parts == []


async def test_a_timeout_is_a_failed_attempt_of_unreported_cost(script):
    script([1.0, await _a_resolution(), await _a_resolution()])
    outcome = await tell(
        DUNE, model_for=rehearsed, publish=Shown(), pauses=NO_PAUSES, timeout_s=0.02
    )
    assert isinstance(outcome, Told)
    assert outcome.attempts == 2
    assert outcome.spend.unreported == 1


async def test_two_inventions_one_of_which_moved_an_outcome_are_retried(script):
    kept = await _a_resolution()
    moved = dataclasses.replace(kept, corrections=(invented(True), invented(False)))
    script([moved, kept])
    shown = Shown()
    outcome = await tell(DUNE, model_for=rehearsed, publish=shown, pauses=NO_PAUSES)
    assert isinstance(outcome, Told)
    assert outcome.attempts == 2
    assert outcome.resolution is kept
    assert shown.parts == list(parts_of(kept.episode, kept.consequences))


@pytest.mark.parametrize(
    "corrections",
    [
        pytest.param((invented(True),), id="one-invention-that-moved"),
        pytest.param((invented(False), invented(False)), id="two-that-moved-nothing"),
    ],
)
async def test_an_episode_is_kept_with_one_invention_or_with_inventions_that_moved_nothing(
    script, corrections
):
    kept = dataclasses.replace(await _a_resolution(), corrections=corrections)
    script([kept])
    outcome = await tell(DUNE, model_for=rehearsed, publish=Shown(), pauses=NO_PAUSES)
    assert isinstance(outcome, Told)
    assert outcome.attempts == 1


async def test_moved_outcomes_on_every_attempt_leave_the_threshold_untold(script):
    moved = dataclasses.replace(
        await _a_resolution(), corrections=(invented(True), invented(True))
    )
    script([moved] * MAX_ATTEMPTS)
    outcome = await tell(DUNE, model_for=rehearsed, publish=Shown(), pauses=NO_PAUSES)
    assert isinstance(outcome, Untold)
    assert outcome.failure == "moved-outcome"
