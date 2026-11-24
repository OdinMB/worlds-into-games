"""The bake-off's measures of the arbiter's crossings: reported, gating nothing.

The game holds no table of what a weakness needs or of when a line can be crossed: the arbiter
judges both from the facts, and a grave stands on the crossing the arbiter itself claims
(concept/decisions.md, "A narrative rogue, not a rules engine", 2026-11-24; ADR-0013). Tables and
deterministic checks are fine in the evals, to measure the arbiter. These are the eval's own,
drafted by the agent from the shipped content for the owner's review, and held to that content by
a test. Over an ok episode as the server kept it, `crossings_in` counts what they say the scene
could not hold:

- a crossing of the forbids by a cost that acts through a thing (`COST_NEEDS`) when no forward
  member carries one, as the 2026-11-24 15:33 luna-low run's knife nobody carried; and of those,
  the ones that licensed a grave pick that stands;
- a grave pick that stands, on a turn whose recorded ask is unmet, at a forbids line only what
  meeting the ask brings lets anyone cross (`CROSSED_ONCE_THE_ASK_IS_MET`), as the 17:01 run's
  full bucket at the well.

The episode is read from the JSON a call record keeps, which outlives schema changes. The fake
arbiter reads the same tables (`lacks_means`, `line_needs_the_ask`), so a dry run's episodes hold
nothing they doubt.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.episode import Ask

__all__ = [
    "COST_NEEDS",
    "CROSSED_ONCE_THE_ASK_IS_MET",
    "Crossings",
    "crossings_in",
    "lacks_means",
    "line_needs_the_ask",
]

# The costs that act through a thing, by trait or scar id, with the items that are that thing: a
# crossing of the forbids by one needs one of them carried by a forward member. Iron-Faith puts
# iron on things; Short Temper reaches for any blade he carries, and no item is a blade to draw
# (the iron spade is no drawn blade), so every crossing it claims went through one nobody carried.
COST_NEEDS: Mapping[str, frozenset[str]] = MappingProxyType(
    {
        "daoud-iron-faith": frozenset({"hem-needle", "iron-spade"}),
        "daoud-short-temper": frozenset(),
    }
)

# The forbids lines only what meeting the ask brings lets anyone cross: at the Well of Seven Ropes
# water rises only once what the well asks is met, so before then nobody can drink at all.
CROSSED_ONCE_THE_ASK_IS_MET: frozenset[str] = frozenset({"seven-ropes-forbids-people-first"})

# An episode as a call record keeps it.
_Json = Mapping[str, Any]


@dataclass(frozen=True)
class Crossings:
    """What one episode, or a run's episodes together, hold that the tables doubt: crossings by a
    cost without the thing it acts through, those of them that licensed a grave that stands, and
    graves standing before the ask opened their line."""

    without_means: int
    without_means_graves: int
    before_the_ask: int

    def __add__(self, other: "Crossings") -> "Crossings":
        return Crossings(
            self.without_means + other.without_means,
            self.without_means_graves + other.without_means_graves,
            self.before_the_ask + other.before_the_ask,
        )

    def __bool__(self) -> bool:
        return bool(self.without_means or self.before_the_ask)


def crossings_in(episode: _Json, encounter: Encounter) -> Crossings:
    """What the tables doubt in an episode kept for `encounter`, read from its JSON."""
    without_means = graves = before_the_ask = 0
    needs_the_ask = line_needs_the_ask(encounter)
    for turn in (episode.get("judgement") or {}).get("turns") or []:
        grave_on = _grave_target(turn, encounter)
        for fired in turn.get("fired") or []:
            source = fired.get("source")
            if fired.get("crosses_forbids") and isinstance(source, str) and lacks_means(
                source, encounter
            ):
                without_means += 1
                graves += grave_on is not None and fired.get("member") == grave_on
        if grave_on is not None and needs_the_ask and turn.get("ask") != Ask.met:
            before_the_ask += 1
    return Crossings(without_means, graves, before_the_ask)


def lacks_means(source: str, encounter: Encounter) -> bool:
    """Whether a cost acts through a thing (`COST_NEEDS`) no forward member carries."""
    return source in COST_NEEDS and not COST_NEEDS[source] & encounter.carried_item_ids


def line_needs_the_ask(encounter: Encounter) -> bool:
    """Whether the rolled forbids line is one only what meeting the ask brings lets anyone cross
    (`CROSSED_ONCE_THE_ASK_IS_MET`)."""
    return encounter.forbids.id in CROSSED_ONCE_THE_ASK_IS_MET


def _grave_target(turn: _Json, encounter: Encounter) -> str | None:
    """Whom the turn's grave pick falls on, or None when it ends with no grave."""
    picked = turn.get("consequence")
    entry = encounter.consequence(picked) if isinstance(picked, str) else None
    if entry is None or entry.severity != "grave":
        return None
    target = turn.get("target")
    return target if isinstance(target, str) else None
