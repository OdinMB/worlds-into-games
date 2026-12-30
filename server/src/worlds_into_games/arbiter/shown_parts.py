"""The parts of an episode the player may be shown, in the order the book shows them (ADR-0018).

A step (the code's turn) opens with its title, shows its beats in order, and ends with the
consequence that stands for it, or none: a step's consequence card closes its step. `parts_of`
gives that sequence for a finished, enforced episode: the game shows a held-back telling through
it, and History reads a past one again the same way. `arbiter.live_episode` gives the same
sequence while the arbiter's call streams.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from worlds_into_games.arbiter.consequences import AppliedConsequence
from worlds_into_games.arbiter.episode import Beat, Episode

__all__ = ["ShownBeat", "ShownPart", "StepEnded", "StepOpened", "parts_of"]


@dataclass(frozen=True)
class StepOpened:
    """A step begins: its number (from 1) and its chapter title."""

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
