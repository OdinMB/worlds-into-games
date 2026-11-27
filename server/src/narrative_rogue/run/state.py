"""A run's state, its records and the player's stored choices, as frozen models kept as JSON.

Every action on a run is a pure function from one `RunState` to the next (`run.roll`,
`run.night`, `run.aftermath`), and `run.store` keeps the latest one on disk (ADR-0016). The run
always stands at the night before its next threshold: the `Night` holds what the night's
consequences carried into it and what the player has done in it so far, and moves into that
threshold's record once it is crossed. The state holds no personal data: content ids, the
player's choices and the told episodes.
"""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from narrative_rogue.arbiter import Episode, RolledParts
from narrative_rogue.content.models import Id, SlotName
from narrative_rogue.engine.cost import LLMUsage

__all__ = [
    "CrewState",
    "ForwardChoice",
    "HeardClue",
    "Job",
    "Night",
    "RecordedConsequence",
    "RunEnd",
    "RunState",
    "ScoutJob",
    "SetOut",
    "Spend",
    "TendJob",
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
    unscarred, their scars, and the threshold they were lost at. Whether they are weary is the
    night's to say: they are when they work one of its jobs (`Night.workers`)."""

    member: Id
    item: Id | None = None
    wounds: tuple[Id, ...] = ()
    scars: tuple[Id, ...] = ()
    lost_at: int | None = None

    @property
    def walking(self) -> bool:
        return self.lost_at is None


# --- the night before a threshold ----------------------------------------------------------------


class ScoutJob(_State):
    """A member sent to scout one part of the threshold ahead, which turned face-up."""

    kind: Literal["scout"] = "scout"
    member: Id
    part: SlotName


class TendJob(_State):
    """A member who tended a patient's wound into its scar, paying an item from the spares, or
    nothing (`item` None) where a good word waived it."""

    kind: Literal["tend"] = "tend"
    member: Id
    patient: Id
    wound: Id
    item: Id | None = None


Job = Annotated[ScoutJob | TendJob, Field(discriminator="kind")]


class HeardClue(_State):
    """A clue a member told when asked what they remember: who told it, and the clue's id."""

    member: Id
    clue: Id


class Night(_State):
    """The night before a threshold. What the last threshold's consequences carried into it: a
    job more or fewer (`job_change`), Tend's item waived by a good word (`waivers`), and the parts
    of the threshold ahead turned face-up, in the order turned (a free scout's, then each
    Scout's). What the player did in it: the jobs assigned and the clue heard. `closed` once the
    crew set out from it and the threshold was left untold: Set out ended the night, so it takes
    no more jobs or asks, while what it holds stands for the next Set out."""

    job_change: int = 0
    waivers: int = 0
    face_up: tuple[SlotName, ...] = ()
    jobs: tuple[Job, ...] = ()
    clues: tuple[HeardClue, ...] = ()
    closed: bool = False

    @property
    def workers(self) -> tuple[str, ...]:
        """The members on a job tonight, who arrive weary at the threshold."""
        return tuple(job.member for job in self.jobs)

    @property
    def asked(self) -> str | None:
        """The member asked what they remember tonight, if any: one ask a night."""
        return self.clues[0].member if self.clues else None

    @property
    def waivers_left(self) -> int:
        """The good words not yet spent on a Tend."""
        return self.waivers - sum(
            1 for job in self.jobs if isinstance(job, TendJob) and job.item is None
        )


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
    """A crossed threshold: the night before it, the loadout committed, the hook and its
    subject, the enforced episode, what stood, who was lost, which items left and which joined
    the spares, and the attempts and spend it took."""

    index: int
    challenge: Id
    night: Night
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
    """How the run ended, and at which threshold: the road walked to its end (`arrived`) or
    fewer than three still walking (`too-few-walk`), both at the threshold crossed last; or the
    player left it to begin a new run (`left`), at the threshold the crew faced next."""

    reason: Literal["arrived", "too-few-walk", "left"]
    at: int


class RunState(_State):
    """One run: its id (a uuid4 hex), the seed every random choice draws from, the hash of the
    content it was rolled on, the road, the index of the next threshold, the crew, the spare
    items, the night before the next threshold (a run opens at one with nothing carried), the
    crossed thresholds, the spend, and its end."""

    id: str
    seed: int
    content_hash: str
    created: datetime
    road: tuple[ThresholdRoll, ...]
    position: int = 0
    crew: tuple[CrewState, ...]
    spares: tuple[Id, ...] = ()
    night: Night = Night()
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
