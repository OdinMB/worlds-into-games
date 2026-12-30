"""The arbiter's one call per encounter, end to end, with its measurement (ADR-0002).

`resolve_encounter` makes one structured call on the model it is given or builds: no validation
retry, no retry inside the provider's SDK on a model it builds, and no other model to fall back to
(the owner's "When the judge fails", 2026-11-24; ADR-0012). Retrying a failed call on the same
model belongs to the game's telling, `run/telling.py` (ADR-0020, ADR-0040).

It owns the call's measurement: its own `tracked_calls` around the call (whose entries also reach
any tracking already running), a `StreamTimer` for the first token, the first visible text and
the estimated first beat, and the call's wall-clock total; a `LiveEpisode`, when the caller gives
one, reads the same stream to show the episode as it is written (ADR-0018). The parsed episode
then goes through `enforce` (references, shape, the consequence rules), and the enforced one
through `applied_consequences`, `members_lost` and `items_gone`.

The game's aftermath list, what the crew gained and lost, is the applied consequences' names plus
the items spent on the ask. The arbiter writes no such list, so a pick the server dropped can
never appear in it.

A refusal, an unreadable or truncated reply and an unrepairable episode are raised as
`ArbiterFailure`, which carries the call's usage and timing, so a failed call's spend still
counts. Transport errors propagate unchanged.
"""

import time
from dataclasses import dataclass
from typing import Any, Literal

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models import BaseChatModel
from loguru import logger

from worlds_into_games.arbiter.consequences import (
    AppliedConsequence,
    applied_consequences,
    members_lost,
)
from worlds_into_games.arbiter.corrections import Correction
from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.arbiter.enforce import EpisodeRejected, enforce
from worlds_into_games.arbiter.episode import Episode, TurnJudgement, episode_form
from worlds_into_games.arbiter.episode_stream import first_beat_offset
from worlds_into_games.arbiter.inventory import items_gone
from worlds_into_games.arbiter.live_episode import LiveEpisode
from worlds_into_games.arbiter.prompt import render_encounter, system_prompt
from worlds_into_games.engine.cost import LLMUsage, tracked_calls
from worlds_into_games.engine.llm import (
    CallFailureKind,
    LLMRefusal,
    ModelTier,
    StructuredOutputError,
    effort_overrides,
    failure_kind,
    generate_structured,
)
from worlds_into_games.engine.streaming import StreamTimer

__all__ = [
    "ARBITER_MAX_OUTPUT_TOKENS",
    "ArbiterFailure",
    "FailureKind",
    "Resolution",
    "Timing",
    "estimated_first_beat",
    "resolve_encounter",
]

# The cap on one episode's output tokens, reasoning included. Provisional until the bake-off sets
# it from the longest output it measures. Raised from 8000 after the smoke run (2026-11-23), where
# Luna at high effort spent 7671 reasoning tokens and was cut off before writing the episode.
ARBITER_MAX_OUTPUT_TOKENS = 16000

# The call's own failures, and an episode that parsed but could not be repaired.
FailureKind = CallFailureKind | Literal["rejected"]


@dataclass(frozen=True)
class Timing:
    """Seconds from the start of the call: the first token of any kind (reasoning included), the
    first visible text, the estimated moment the first narrated beat was complete, and the whole
    call. All but the whole call need a streamed call and are None without one."""

    first_token_s: float | None
    first_text_s: float | None
    first_beat_s: float | None
    total_s: float | None


@dataclass(frozen=True)
class Resolution:
    """One resolved encounter: the episode as parsed and as the game may show it, every change
    made between the two, the consequences that stand (one per kept pick, in turn order), who is
    Lost, which carried items leave the loadout, and the call's usage and timing."""

    raw_episode: Episode
    episode: Episode
    corrections: tuple[Correction, ...]
    consequences: tuple[AppliedConsequence, ...]
    members_lost: tuple[str, ...]
    items_gone: tuple[str, ...]
    # None only when the model reported no usage; its cost is then unknown, not zero.
    usage: LLMUsage | None
    timing: Timing

    @property
    def cost_usd(self) -> float:
        """What the call cost, as tracked for its model (0.0 when unpriced or unreported)."""
        return self.usage.cost_usd if self.usage else 0.0


class ArbiterFailure(Exception):
    """The call produced no episode the game can show.

    `kind` is `refusal`, `invalid` (unparseable), `truncated` (cut off at the output cap) or
    `rejected` (parsed but unrepairable, kept as `raw_episode`). `stop_reason` is the provider's
    own, where the call reported one. The call's `usage` and `timing` are attached all the same.
    """

    def __init__(
        self,
        kind: FailureKind,
        *,
        stop_reason: str | None,
        usage: LLMUsage | None,
        timing: Timing,
        detail: str,
        raw_episode: Episode | None = None,
    ) -> None:
        super().__init__(f"arbiter {kind} (stop reason: {stop_reason}): {detail}")
        self.kind: FailureKind = kind
        self.stop_reason = stop_reason
        self.usage = usage
        self.timing = timing
        self.raw_episode = raw_episode

    @property
    def cost_usd(self) -> float:
        return self.usage.cost_usd if self.usage else 0.0


def estimated_first_beat(timer: StreamTimer) -> float | None:
    """When the first narrated beat was complete in the streamed text, or None if it never was."""
    offset = first_beat_offset(timer.text)
    return timer.time_at_offset(offset) if offset is not None else None


async def resolve_encounter(
    encounter: Encounter,
    *,
    chat_model: BaseChatModel | None = None,
    tier: ModelTier = ModelTier.small,
    effort: str | None = None,
    measure_stream: bool = True,
    live: LiveEpisode | None = None,
) -> Resolution:
    """Judge and narrate `encounter` in one call, then make the episode legal for it.

    With no `chat_model`, the tier's model is built with `effort` and the output cap, and
    streams, which times the first token and first beat; `measure_stream=False` builds it
    unstreamed and untimed, the fallback if streaming misbehaves (a reply cut off at the cap may
    then report no usage). `live`, when given, reads the call's stream beside the timer and
    shows the episode's parts as they are written; an unstreamed call gives it nothing to read.
    """
    raw, usage, timing = await _measured_call(
        encounter, chat_model, tier, effort, measure_stream, live
    )
    try:
        enforced = enforce(raw, encounter)
    except EpisodeRejected as error:
        failure = ArbiterFailure(
            "rejected",
            stop_reason=None,
            usage=usage,
            timing=timing,
            detail=str(error),
            raw_episode=raw,
        )
        _log_failure(failure, encounter)
        raise failure from error
    resolution = Resolution(
        raw_episode=raw,
        episode=enforced.episode,
        corrections=enforced.corrections,
        consequences=applied_consequences(encounter, enforced.episode),
        members_lost=members_lost(encounter, enforced.episode),
        items_gone=items_gone(encounter, enforced.episode),
        usage=usage,
        timing=timing,
    )
    _log_resolution(resolution, encounter)
    return resolution


async def _measured_call(
    encounter: Encounter,
    chat_model: BaseChatModel | None,
    tier: ModelTier,
    effort: str | None,
    measure_stream: bool,
    live: LiveEpisode | None,
) -> tuple[Episode, LLMUsage | None, Timing]:
    """The one model call with its usage and timing; a refusal or a reply that does not parse
    raised as `ArbiterFailure`."""
    # Only a model built here takes these; an injected one comes configured. One attempt is one
    # request: the SDK's own retries are off, since the caller's loop is the only retry layer and
    # counts every call (the game's telling, ADR-0020 and ADR-0040; the bake-off's capped call).
    overrides: dict[str, Any] = (
        {
            "max_tokens": ARBITER_MAX_OUTPUT_TOKENS,
            "max_retries": 0,
            **effort_overrides(tier, effort),
        }
        if chat_model is None
        else {}
    )
    timer = StreamTimer() if measure_stream else None
    callbacks: list[BaseCallbackHandler] = [
        handler for handler in (timer, live) if handler is not None
    ]
    started = time.perf_counter()
    episode: Episode | None = None
    error: LLMRefusal | StructuredOutputError | None = None
    with tracked_calls() as calls:
        try:
            episode = await generate_structured(
                system_prompt(encounter.setting),
                render_encounter(encounter),
                episode_form(encounter.setting.words),
                chat_model=chat_model,
                tier=tier,
                label=f"arbiter {encounter.challenge.id}",
                max_attempts=1,
                callbacks=callbacks or None,
                stream=measure_stream,
                **overrides,
            )
        except (LLMRefusal, StructuredOutputError) as caught:
            error = caught
    elapsed = time.perf_counter() - started
    usage = calls[-1] if calls else None
    timing = Timing(
        first_token_s=timer.first_token_at if timer else None,
        first_text_s=timer.first_text_at if timer else None,
        first_beat_s=estimated_first_beat(timer) if timer else None,
        total_s=elapsed,
    )
    if error is not None:
        failure = _failure(error, usage, timing)
        _log_failure(failure, encounter)
        raise failure from error
    assert episode is not None
    return episode, usage, timing


def _failure(
    error: LLMRefusal | StructuredOutputError, usage: LLMUsage | None, timing: Timing
) -> ArbiterFailure:
    return ArbiterFailure(
        failure_kind(error),
        stop_reason=error.stop_reason,
        usage=usage,
        timing=timing,
        detail=str(error),
    )


def _seconds(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}s"


def _pick(turn: TurnJudgement) -> str:
    """A turn's pick for the log: the entry id with its target, the entry id alone, or none."""
    if turn.consequence is None:
        return "none"
    return f"{turn.consequence} on {turn.target}" if turn.target else turn.consequence


def _log_resolution(resolution: Resolution, encounter: Encounter) -> None:
    usage, timing = resolution.usage, resolution.timing
    if usage is None:
        logger.warning("Arbiter call on {} reported no usage; its cost is unknown",
                       encounter.challenge.id)
    logger.info(
        "Arbiter [{}] {}: picks {}, {} correction(s), lost {}, items gone {}, ${:.6f}; first "
        "token {}, first text {}, first beat {}, total {}",
        usage.model if usage else "unknown model",
        encounter.challenge.id,
        [_pick(turn) for turn in resolution.episode.judgement.turns],
        len(resolution.corrections),
        list(resolution.members_lost),
        list(resolution.items_gone),
        resolution.cost_usd,
        _seconds(timing.first_token_s),
        _seconds(timing.first_text_s),
        _seconds(timing.first_beat_s),
        _seconds(timing.total_s),
    )


def _log_failure(failure: ArbiterFailure, encounter: Encounter) -> None:
    logger.warning(
        "Arbiter [{}] {} failed: {} (stop reason {}), ${:.6f}; total {}",
        failure.usage.model if failure.usage else "unknown model",
        encounter.challenge.id,
        failure.kind,
        failure.stop_reason,
        failure.cost_usd,
        _seconds(failure.timing.total_s),
    )
