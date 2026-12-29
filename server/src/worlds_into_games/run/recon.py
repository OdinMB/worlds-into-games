"""What a recon action at a resting place reveals of the road ahead (ADR-0031).

A recon looks at the next `ahead` thresholds from the run's position, the next one included, cut
at the road's end. A threshold there counts when it still hides something: for `part`, a part not
yet face-up; for `clue`, a clue not yet heard of the rolled variant of a part not yet face-up.
Each counting threshold gets one reveal, drawn among its candidates from the run's seed for that
threshold and action (`rng_for`), so nothing repeats and the same run reveals the same. For a
clue the part is drawn first, then its clue, so a variant with two clues is not favoured. A part
turned face-up makes its clues moot but leaves those heard in the record. Clues are always true:
they are the rolled variant's own.
"""

import random
from dataclasses import dataclass

from worlds_into_games.content.library import Content
from worlds_into_games.content.models import ReconEffect, SlotName
from worlds_into_games.run.roll import rng_for
from worlds_into_games.run.state import FaceUp, KnownClue, RunState

__all__ = ["Revealed", "reveal"]


@dataclass(frozen=True)
class Revealed:
    """What one recon brought to light: parts turned face-up, or clues heard."""

    face_up: tuple[FaceUp, ...] = ()
    clues: tuple[KnownClue, ...] = ()

    @property
    def nothing(self) -> bool:
        return not self.face_up and not self.clues


def reveal(state: RunState, content: Content, action_id: str, effect: ReconEffect) -> Revealed:
    """What the recon `action_id` reveals taken from where the run stands: one thing for each
    threshold within its reach that still hides something, or nothing."""
    window = range(state.position, min(state.position + effect.ahead, len(state.road)))
    match effect.reveals:
        case "part":
            parts = (_part(state, threshold, action_id) for threshold in window)
            return Revealed(face_up=tuple(face for face in parts if face is not None))
        case "clue":
            clues = (_clue(state, content, threshold, action_id) for threshold in window)
            return Revealed(clues=tuple(clue for clue in clues if clue is not None))


def _rng(state: RunState, threshold: int, action_id: str) -> random.Random:
    return rng_for(state.seed, threshold, "recon", action_id)


def _part(state: RunState, threshold: int, action_id: str) -> FaceUp | None:
    hidden = state.face_down_at(threshold)
    if not hidden:
        return None
    part = _rng(state, threshold, action_id).choice(hidden)
    return FaceUp(threshold=threshold, part=part, action=action_id)


def _clue(state: RunState, content: Content, threshold: int, action_id: str) -> KnownClue | None:
    heard = {known.clue for known in state.clues}
    unheard: dict[SlotName, list[str]] = {}
    for part in state.face_down_at(threshold):
        variant = content.variants.get(state.road[threshold].rolled.of(part))
        clues = [clue.id for clue in variant.clues if clue.id not in heard] if variant else []
        if clues:
            unheard[part] = clues
    if not unheard:
        return None
    rng = _rng(state, threshold, action_id)
    part = rng.choice(list(unheard))
    return KnownClue(threshold=threshold, clue=rng.choice(unheard[part]), action=action_id)
