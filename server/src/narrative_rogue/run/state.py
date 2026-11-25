"""A run's state, its records and the player's stored choices, as frozen models kept as JSON.

Every action on a run is a pure function from one `RunState` to the next (`run.roll`,
`run.aftermath`), and `run.store` keeps the latest one on disk (ADR-0016). The state holds no
personal data: content ids, the player's choices and the told episodes.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from narrative_rogue.arbiter import Episode, RolledParts
from narrative_rogue.content.models import Id
from narrative_rogue.engine.cost import LLMUsage

__all__ = [
    "CrewState",
    "ForwardChoice",
    "RecordedConsequence",
    "RunEnd",
    "RunState",
    "SetOut",
    "Spend",
    "ThresholdRecord",
    "ThresholdRoll",
]


class _State(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- the player's choices ------------------------------------------------------------------------


class ForwardChoice(_State):
    """A member the player sends forward, the stance they take, and whether they carry the one
    item they hold."""

    member: Id
    stance: Id
    carries_item: bool = False


class SetOut(_State):
    """The loadout the player commits at a threshold. The run's rules and the arbiter's check
    whether it holds (`run.threshold`); this is only its shape."""

    forward: tuple[ForwardChoice, ...]
    rite: Id | None = None
    customs: tuple[Id, ...] = ()


# --- the road and the crew -----------------------------------------------------------------------


class ThresholdRoll(_State):
    """One threshold as rolled when the run began: its challenge, the variant of each part, the
    conditions there, and the rumours the crew heard about it before arriving."""

    challenge: Id
    rolled: RolledParts
    conditions: tuple[Id, ...]
    rumours: tuple[Id, ...] = ()


class CrewState(_State):
    """One crew member as the run stands: the item they hold, the wound cards they hold
    unscarred, their scars, whether they worked a camp job last night, and the threshold they
    were lost at."""

    member: Id
    item: Id | None = None
    wounds: tuple[Id, ...] = ()
    scars: tuple[Id, ...] = ()
    weary: bool = False
    lost_at: int | None = None

    @property
    def walking(self) -> bool:
        return self.lost_at is None


class Spend(_State):
    """What model calls cost: how many were made, the dollars reported, and how many reported no
    usage, whose cost is unknown rather than zero."""

    calls: int = 0
    dollars: float = 0.0
    unreported: int = 0

    @classmethod
    def of_call(cls, usage: LLMUsage | None) -> "Spend":
        """One call: its reported cost, or one call of unknown cost without usage."""
        if usage is None:
            return cls(calls=1, unreported=1)
        return cls(calls=1, dollars=usage.cost_usd)

    def plus(self, other: "Spend") -> "Spend":
        return Spend(
            calls=self.calls + other.calls,
            dollars=self.dollars + other.dollars,
            unreported=self.unreported + other.unreported,
        )


class RecordedConsequence(_State):
    """A consequence that stood: its step (1-3), its entry's id, and what it fell on."""

    turn: int
    entry: Id
    target: Id | None = None


class ThresholdRecord(_State):
    """A crossed threshold: the loadout committed, the hook and its subject, the enforced
    episode, what stood, who was lost, which items left and which joined the spares, and the
    attempts and spend it took. The night after it reads its consequences from here."""

    index: int
    challenge: Id
    set_out: SetOut
    hook: Id | None
    hook_subject: Id | None
    episode: Episode
    consequences: tuple[RecordedConsequence, ...]
    members_lost: tuple[Id, ...]
    items_gone: tuple[Id, ...]
    items_gained: tuple[Id, ...]
    attempts: int
    spend: Spend


class RunEnd(_State):
    """How the run ended, and at which threshold: the road walked to its end, or fewer than
    three still walking."""

    reason: Literal["arrived", "too-few-walk"]
    at: int


class RunState(_State):
    """One run: its id (a uuid4 hex), the seed every random choice draws from, the hash of the
    content it was rolled on, the road, the index of the next threshold, the crew, the spare
    items, the crossed thresholds, the spend, and its end."""

    id: str
    seed: int
    content_hash: str
    created: datetime
    road: tuple[ThresholdRoll, ...]
    position: int = 0
    crew: tuple[CrewState, ...]
    spares: tuple[Id, ...] = ()
    history: tuple[ThresholdRecord, ...] = ()
    spend: Spend = Spend()
    ended: RunEnd | None = None

    @property
    def walking(self) -> tuple[CrewState, ...]:
        """The crew members not lost, in crew order."""
        return tuple(member for member in self.crew if member.walking)

    @property
    def next_threshold(self) -> ThresholdRoll | None:
        """The threshold the crew face next, or None once the run has ended."""
        if self.ended is not None or self.position >= len(self.road):
            return None
        return self.road[self.position]

    def member(self, member_id: str) -> CrewState | None:
        return next((member for member in self.crew if member.member == member_id), None)
