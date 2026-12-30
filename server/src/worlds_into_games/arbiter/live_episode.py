"""The parts of an episode the player may be shown, in the order the book shows them, from a
finished episode or from one being streamed (ADR-0018).

A step (the code's turn) opens with its title, shows its beats in order, and ends with the
consequence that stands for it, or none: a step's consequence card closes its step. `parts_of`
gives that sequence for a finished, enforced episode: the game shows a held-back telling through
it, and History will re-read a past one the same way.

`LiveEpisode` gives the same sequence while the arbiter's call streams. The judgement is written
before the story and decides every gain and loss, so once it closes it is repaired
(`enforce_judgement`) and clamped (`clamp_judgement`) exactly as `enforce` does within the whole
episode, and each beat then goes through the same `TurnRepair` that `enforce_turn` composes. What
streams therefore equals `parts_of` of the episode `enforce` returns, provided the call keeps it.

The rest of the attempt is held back, never shown, when what it would show could still change:

- the judgement dropped an invented fired cost or item spent on the ask whose drop moved the
  outcome, so whether the episode is kept or retried needs the whole episode's count of
  inventions (ADR-0020); a drop that moved nothing is kept however many there are, and streams;
- the judgement does not validate or has other than three turns (`enforce` rejects it);
- a story part arrives before the judgement, or a beat before its turn's title (a second
  judgement or title, too);
- a turn ends with no beat kept (`enforce` rejects it), or the handler itself fails.

A held-back telling is shown once its episode is complete and kept. A beat that fails validation
is skipped: the whole reply will not parse either, and the telling retries. Turns past the third
are ignored; `enforce` rejects the episode.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from loguru import logger
from pydantic import ValidationError

from worlds_into_games.arbiter.consequences import (
    AppliedConsequence,
    applied_from_judgement,
    clamp_judgement,
)
from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.arbiter.enforce import enforce_judgement
from worlds_into_games.arbiter.enforce_story import TurnRepair, cost_takers
from worlds_into_games.arbiter.episode import Beat, Episode, Judgement
from worlds_into_games.arbiter.episode_stream import (
    BeatText,
    EpisodeReader,
    JudgementText,
    RawPart,
    TurnClosed,
    TurnTitle,
)
from worlds_into_games.arbiter.limits import TURNS
from worlds_into_games.arbiter.repair_log import EpisodeRejected, RepairLog
from worlds_into_games.engine.streaming import visible_text

__all__ = ["LiveEpisode", "ShownBeat", "ShownPart", "StepEnded", "StepOpened", "parts_of"]


@dataclass(frozen=True)
class StepOpened:
    """A step begins: its number (1-3) and its chapter title."""

    turn: int
    title: str


@dataclass(frozen=True)
class ShownBeat:
    """One beat of a step, as enforced."""

    turn: int
    beat: Beat


@dataclass(frozen=True)
class StepEnded:
    """A step is over, with the consequence that stands for it, or None."""

    turn: int
    consequence: AppliedConsequence | None


ShownPart = StepOpened | ShownBeat | StepEnded


def parts_of(
    episode: Episode, consequences: Sequence[AppliedConsequence]
) -> tuple[ShownPart, ...]:
    """Every part of a finished episode, step by step. Pass the enforced episode and the
    consequences that stand (`Resolution.consequences`), so nothing the server dropped shows."""
    by_turn = {applied.turn: applied for applied in consequences}
    parts: list[ShownPart] = []
    for number, turn in enumerate(episode.turns, start=1):
        parts.append(StepOpened(turn=number, title=turn.title))
        parts.extend(ShownBeat(turn=number, beat=beat) for beat in turn.beats)
        parts.append(StepEnded(turn=number, consequence=by_turn.get(number)))
    return tuple(parts)


class LiveEpisode(BaseCallbackHandler):
    """A callback handler for one streamed arbiter call (`resolve_encounter(live=...)`): it reads
    the reply's visible text as it arrives and publishes each part the player may be shown, the
    moment it is known, or holds the rest of the attempt back (module docstring). `shown` is
    what it published."""

    # Read each chunk on the event loop as it arrives, so parts are published there, in order.
    run_inline = True

    def __init__(self, encounter: Encounter, publish: Callable[[ShownPart], None]) -> None:
        self._encounter = encounter
        self._publish = publish
        self._reader = EpisodeReader()
        self._shown: list[ShownPart] = []
        self._held = False
        # The judgement as repaired, and the consequences that stand by turn number (1-3).
        self._judgement: Judgement | None = None
        self._applied: dict[int, AppliedConsequence] = {}
        # Each opened turn's repair, by its index (from 0).
        self._turns: dict[int, TurnRepair] = {}

    @property
    def shown(self) -> tuple[ShownPart, ...]:
        """Every part published so far, in order; empty when none was."""
        return tuple(self._shown)

    def on_llm_new_token(
        self, token: str | list[str | dict[str, Any]], **kwargs: Any
    ) -> None:
        # langchain-core passes the chunk's whole content here, blocks included.
        if self._held or not token:
            return
        text = visible_text(token)
        if not text:
            return
        try:
            for part in self._reader.feed(text):
                self._read(part)
                if self._held:
                    return
        except Exception:
            logger.exception(
                "The live episode of {} failed; the rest of the attempt is held back",
                self._encounter.challenge.id,
            )
            self._held = True

    def _read(self, part: RawPart) -> None:
        match part:
            case JudgementText(json=text):
                self._judged(text)
            case TurnTitle(turn=index, title=title):
                self._opened(index, title)
            case BeatText(turn=index, position=position, json=text):
                self._beat(index, position, text)
            case TurnClosed(turn=index):
                self._closed(index)

    def _judged(self, text: str) -> None:
        if self._judgement is not None:
            self._hold("a second judgement")
            return
        try:
            judgement = Judgement.model_validate_json(text)
        except ValidationError:
            self._hold("a judgement that does not validate")
            return
        if len(judgement.turns) != TURNS:
            self._hold(f"a judgement of {len(judgement.turns)} turns")
            return
        repaired, a_drop_moved_the_outcome = enforce_judgement(judgement, self._encounter)
        if a_drop_moved_the_outcome:
            self._hold("a judgement whose dropped invention moved the outcome")
            return
        clamped, _ = clamp_judgement(repaired, self._encounter)
        self._judgement = repaired
        self._applied = {
            applied.turn: applied for applied in applied_from_judgement(self._encounter, clamped)
        }

    def _opened(self, index: int, title: str) -> None:
        if index >= TURNS:
            return
        if self._judgement is None or index in self._turns:
            self._hold(f"turn {index + 1}'s title before the judgement, or twice")
            return
        self._turns[index] = TurnRepair(
            index,
            encounter=self._encounter,
            cost_takers=cost_takers(self._judgement.turns[index]),
            log=RepairLog(),
        )
        self._show(StepOpened(turn=index + 1, title=title))

    def _beat(self, index: int, position: int, text: str) -> None:
        if index >= TURNS:
            return
        repair = self._turns.get(index)
        if repair is None:
            self._hold(f"a beat of turn {index + 1} before its judgement or its title")
            return
        try:
            beat = Beat.model_validate_json(text)
        except ValidationError:
            return
        kept = repair.add(position, beat)
        if kept is not None:
            self._show(ShownBeat(turn=index + 1, beat=kept))

    def _closed(self, index: int) -> None:
        if index >= TURNS:
            return
        repair = self._turns.get(index)
        if repair is None:
            self._hold(f"turn {index + 1} closed before its judgement or its title")
            return
        try:
            repair.close()
        except EpisodeRejected:
            self._hold(f"turn {index + 1} kept no beat")
            return
        self._show(StepEnded(turn=index + 1, consequence=self._applied.get(index + 1)))

    def _show(self, part: ShownPart) -> None:
        self._publish(part)
        self._shown.append(part)

    def _hold(self, reason: str) -> None:
        self._held = True
        logger.info(
            "Live episode of {}: {}; the rest is shown once the episode is kept",
            self._encounter.challenge.id,
            reason,
        )
