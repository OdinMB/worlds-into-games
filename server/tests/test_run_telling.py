"""Telling one encounter as the owner's "When the judge fails" says: what is retried, after what
pause, what ends the telling at once, what is kept, what each attempt costs, and what the
player is shown."""

import asyncio
import dataclasses
import json
import time
from collections.abc import Sequence
from dataclasses import dataclass

import httpx2
import openai
import pytest

from tests.arbiter_support import dune_encounter, episode_data, judged, liability, make_episode
from worlds_into_games.api.rehearsal import rehearsal
from worlds_into_games.arbiter import (
    Encounter,
    LiveEpisode,
    Resolution,
    ShownPart,
    StepEnded,
    parts_of,
    resolve_encounter,
)
from worlds_into_games.arbiter.corrections import Correction
from worlds_into_games.engine.llm import MissingApiKeyError
from worlds_into_games.evals.fake_model import FakeArbiterChatModel
from worlds_into_games.evals.picks import PickKind, TurnExpectation
from worlds_into_games.run import telling
from worlds_into_games.run.state import Spend
from worlds_into_games.run.telling import MAX_ATTEMPTS, Told, Untold, tell
from worlds_into_games.run.untold import Retold

DUNE = dune_encounter()
TAKEN = "singing-dune-whistler-taken"  # grave, licensed only by a crossing
NO_PAUSES = (0.0, 0.0)
_ANY = TurnExpectation.of((PickKind.good, PickKind.bad, PickKind.none), {})


def rehearsed(encounter: Encounter, attempt: int) -> FakeArbiterChatModel:
    return rehearsal(encounter, f"seed:{attempt}", pause_s=0)


def refusing(encounter: Encounter, attempt: int) -> FakeArbiterChatModel:
    return FakeArbiterChatModel(encounter=encounter, expect=(_ANY, _ANY, _ANY), fault="refusal")


class Shown:
    """A publish callback that keeps what it was given."""

    def __init__(self) -> None:
        self.parts: list[ShownPart | Retold] = []

    def __call__(self, part: ShownPart | Retold) -> None:
        self.parts.append(part)


async def _a_resolution() -> Resolution:
    return await resolve_encounter(DUNE, chat_model=rehearsed(DUNE, 0))


def rate_limit_error_with_retry_after_ms(milliseconds: str) -> openai.RateLimitError:
    # The OpenAI SDK's errors carry httpx2's requests and responses.
    request = httpx2.Request("POST", "https://api.openai.com/v1/responses")
    response = httpx2.Response(429, headers={"retry-after-ms": milliseconds}, request=request)
    return openai.RateLimitError("Error code: 429", response=response, body=None)


def invented(moved: bool) -> Correction:
    return Correction("invented_reference", "turns[0].beats[0].item", "made up", moved)


@dataclass(frozen=True)
class Streamed:
    """An attempt that streams `text` to its live episode, in chunks of 40 characters, before
    its outcome `then` (a resolution, or an exception to raise)."""

    text: str
    then: object


class Script:
    """Stands in for `resolve_encounter`: each call takes the next outcome, raising it if it is
    an exception, sleeping first if it is a number of seconds and streaming first if it is
    `Streamed`; records when it was called, and what each streamed attempt's live episode had
    shown when its stream ended."""

    def __init__(self, outcomes: Sequence[object]) -> None:
        self.outcomes = list(outcomes)
        self.called_at: list[float] = []
        self.models: list[object] = []
        self.live_shown: list[tuple[ShownPart, ...]] = []

    async def __call__(
        self, encounter: Encounter, *, chat_model: object = None, live: LiveEpisode | None = None
    ) -> Resolution:
        self.called_at.append(time.perf_counter())
        self.models.append(chat_model)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, float):
            await asyncio.sleep(outcome)
            outcome = self.outcomes.pop(0)
        if isinstance(outcome, Streamed):
            assert live is not None
            for start in range(0, len(outcome.text), 40):
                live.on_llm_new_token(outcome.text[start : start + 40])
            self.live_shown.append(live.shown)
            outcome = outcome.then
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


async def test_a_transport_error_waits_as_long_as_its_retry_after_asks(script):
    scripted = script([rate_limit_error_with_retry_after_ms("80"), await _a_resolution()])
    outcome = await tell(DUNE, model_for=rehearsed, publish=Shown(), pauses=(0.01, 0.01))
    assert isinstance(outcome, Told)
    assert outcome.attempts == 2
    assert scripted.called_at[1] - scripted.called_at[0] >= 0.08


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


async def test_a_paid_episode_that_cannot_be_shown_still_counts_its_calls(script):
    kept = await _a_resolution()
    assert kept.usage is not None
    kept = dataclasses.replace(kept, usage=dataclasses.replace(kept.usage, cost_usd=0.01))
    script([ConnectionError("connection reset"), kept])

    def broken(part: ShownPart | Retold) -> None:
        raise RuntimeError("a bug in showing a part")

    outcome = await tell(DUNE, model_for=rehearsed, publish=broken, pauses=NO_PAUSES)
    assert outcome == Untold(
        attempts=2, spend=Spend(calls=2, dollars=0.01, unreported=1), failure="error"
    )


async def test_an_episode_whose_showing_breaks_midway_is_taken_back(script):
    script([await _a_resolution()])
    shown = Shown()

    def broken_at_the_first_step_end(part: ShownPart | Retold) -> None:
        if isinstance(part, StepEnded):
            raise RuntimeError("a bug in showing a part")
        shown(part)

    outcome = await tell(
        DUNE, model_for=rehearsed, publish=broken_at_the_first_step_end, pauses=NO_PAUSES
    )
    assert isinstance(outcome, Untold) and outcome.failure == "error"
    assert len(shown.parts) > 1
    assert shown.parts[-1] == Retold()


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


# --- what the player is shown while the episode streams -------------------------------------------


def told_parts(resolution: Resolution) -> list[ShownPart | Retold]:
    return list(parts_of(resolution.episode, resolution.consequences))


def first_turn_of(resolution: Resolution) -> str:
    """The resolution's reply as sent, cut off after its first narrated turn closed."""
    text = resolution.raw_episode.model_dump_json()
    return text[: text.index('},{"title"') + 1]


async def test_the_parts_are_shown_as_they_stream_and_never_twice(script):
    kept = await _a_resolution()
    scripted = script([Streamed(kept.raw_episode.model_dump_json(), kept)])
    shown = Shown()
    outcome = await tell(DUNE, model_for=rehearsed, publish=shown, pauses=NO_PAUSES)
    assert isinstance(outcome, Told)
    assert list(scripted.live_shown[0]) == told_parts(kept)
    assert shown.parts == told_parts(kept)


async def test_over_the_rehearsal_every_part_is_shown_once_in_the_kept_episodes_order():
    for seed in range(8):
        shown = Shown()

        def seeded(encounter: Encounter, attempt: int, seed: int = seed) -> FakeArbiterChatModel:
            return rehearsal(encounter, f"seed:{seed}:{attempt}", pause_s=0)

        outcome = await tell(DUNE, model_for=seeded, publish=shown, pauses=NO_PAUSES)
        assert isinstance(outcome, Told)
        assert shown.parts == told_parts(outcome.resolution)


async def test_a_failure_after_shown_parts_is_retold_before_the_next_attempt(script):
    kept = await _a_resolution()
    script([Streamed(first_turn_of(kept), ConnectionError("connection reset")), kept])
    shown = Shown()
    outcome = await tell(DUNE, model_for=rehearsed, publish=shown, pauses=NO_PAUSES)
    assert isinstance(outcome, Told)
    first_turn = told_parts(kept)[: len(kept.episode.turns[0].beats) + 2]
    assert shown.parts == [*first_turn, Retold(), *told_parts(kept)]


async def test_an_attempt_rejected_after_shown_parts_is_retold():
    # The rehearsal's first attempt narrates its second turn with strangers only: turn 1 shows,
    # the episode is rejected, and the second attempt tells it again.
    def invents_once(encounter: Encounter, attempt: int) -> FakeArbiterChatModel:
        model = rehearsed(encounter, attempt)
        return model.model_copy(update={"fault": "invented_id"}) if attempt == 1 else model

    shown = Shown()
    outcome = await tell(DUNE, model_for=invents_once, publish=shown, pauses=NO_PAUSES)
    assert isinstance(outcome, Told)
    assert outcome.attempts == 2
    retold = shown.parts.index(Retold())
    assert shown.parts[: retold] and shown.parts[retold + 1 :] == told_parts(outcome.resolution)


async def test_an_error_that_ends_the_telling_after_shown_parts_is_retold_too(script):
    kept = await _a_resolution()
    script([Streamed(first_turn_of(kept), KeyError("a bug"))])
    shown = Shown()
    outcome = await tell(DUNE, model_for=rehearsed, publish=shown, pauses=NO_PAUSES)
    assert isinstance(outcome, Untold)
    assert shown.parts[-1] == Retold()


async def test_a_held_back_attempt_is_shown_whole_once_kept(script):
    kept = await _a_resolution()
    # A judgement whose dropped invented fired cost licensed a grave holds the story back while
    # it streams.
    fired = [liability("idris", "nobody-has-this")]
    invented_cost = episode_data([judged(), judged(TAKEN, "idris", fired=fired), judged()])
    scripted = script([Streamed(json.dumps(invented_cost), kept)])
    shown = Shown()
    await tell(DUNE, model_for=rehearsed, publish=shown, pauses=NO_PAUSES)
    assert scripted.live_shown == [()]
    assert shown.parts == told_parts(kept)


async def test_what_was_shown_before_a_hold_back_is_followed_by_the_rest(script):
    kept = await _a_resolution()
    data = json.loads(kept.raw_episode.model_dump_json())
    # The second turn's beats before its title: the stream holds back from there.
    data["turns"][1] = {"beats": data["turns"][1]["beats"], "title": data["turns"][1]["title"]}
    scripted = script([Streamed(json.dumps(data), kept)])
    shown = Shown()
    await tell(DUNE, model_for=rehearsed, publish=shown, pauses=NO_PAUSES)
    assert 0 < len(scripted.live_shown[0]) < len(told_parts(kept))
    assert shown.parts == told_parts(kept)


async def test_shown_parts_the_kept_episode_does_not_begin_with_are_retold(script):
    kept = await _a_resolution()
    scripted = script([Streamed(make_episode().model_dump_json(), kept)])
    shown = Shown()
    await tell(DUNE, model_for=rehearsed, publish=shown, pauses=NO_PAUSES)
    streamed = list(scripted.live_shown[0])
    assert streamed and streamed != told_parts(kept)[: len(streamed)]
    assert shown.parts == [*streamed, Retold(), *told_parts(kept)]
