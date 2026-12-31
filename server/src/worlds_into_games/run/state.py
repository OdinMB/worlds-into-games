"""A run's state, its records and the player's stored choices, as frozen models kept as JSON.

Every action on a run is a pure function from one `RunState` to the next (`run.roll`,
`run.rest`, `run.exchange`, `run.aftermath`), and a store keeps the latest one (`run.store`). The
run stands before its next threshold, and where the road brings the crew to a
resting place first, at that place: the `RestStop` holds the actions taken there, and moves into
that threshold's record once it is crossed. What recon revealed of the road ahead is kept once on
the run, by threshold and by the action that revealed it (ADR-0031), and the rites and customs
the crew know grow at resting places. The state holds no personal data: content ids, the player's
choices and the told episodes.
"""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from worlds_into_games.arbiter import Episode, RolledParts
from worlds_into_games.content.models import SLOT_NAMES, Id, SlotName
from worlds_into_games.engine.cost import LLMUsage

__all__ = [
    "CREW_SIZE",
    "UNREPORTED_CALL_USD",
    "CrewState",
    "FaceUp",
    "ForwardChoice",
    "KnownClue",
    "LearnTaken",
    "ReconTaken",
    "RecordedConsequence",
    "RestStop",
    "RunEnd",
    "RunState",
    "SetOut",
    "Spend",
    "TakenAction",
    "TendTaken",
    "ThresholdRecord",
    "ThresholdRoll",
    "TradeTaken",
]

# Crew members who start a run (`run.roll`), each holding the one item they bring; the run starts
# with no spares (ADR-0037). The client's crew pick and the harness's bots hold copies of their own,
# held to this one by `tests/test_numbers_kept_twice.py`.
CREW_SIZE = 5

# What a call that reported no usage counts for against the cap per run: more than a call usually
# costs, so that a run whose calls keep failing after they were billed still reaches its cap, and
# little enough that a player who tries again through an outage does not.
UNREPORTED_CALL_USD = 0.002

# The world of a run that names none: there was one world when runs did not name theirs (ADR-0064).
# A fact about stored runs, so it does not follow what a server plays when it is told no world.
WORLD_OF_UNNAMED_RUNS = "salt_caravan"


class _State(BaseModel):
    """A part of a run as it is stored, for as long as the store keeps runs. So a change to any
    of these models has to read the runs already stored, and a run that no longer reads answers
    500:

    - a new field has a default, which is what a run stored before it is taken to have said; a
      field is renamed, removed or narrowed only where no stored run can hold the old one;
    - a server rolled back to an older version refuses a field it does not know. Where players'
      runs have to outlive that, the field is left out of what is stored while it stands at its
      default (`exclude_if`, as `RunState.world` is); otherwise every run saved since the change is
      lost to the older server until it is replaced."""

    model_config = ConfigDict(extra="forbid", frozen=True)


# --- the player's choices ------------------------------------------------------------------------


class ForwardChoice(_State):
    """A member the player sends forward, the stance they take (None: no particular one), and
    whether they carry the one item they hold."""

    member: Id
    stance: Id | None = None
    carries_item: bool = False


class SetOut(_State):
    """The loadout the player commits at a threshold. The run's rules and the arbiter's check
    whether it holds (`run.threshold`); this is only its shape. Its lists are capped at the crew's
    size, only to keep a request small: above every rule, so the rules word each refusal a real
    client can meet, and so a rule that tightens later leaves the saved runs readable."""

    forward: Annotated[tuple[ForwardChoice, ...], Field(max_length=CREW_SIZE)]
    rite: Id | None = None
    customs: Annotated[tuple[Id, ...], Field(max_length=CREW_SIZE)] = ()


# --- the road and the crew -----------------------------------------------------------------------


class ThresholdRoll(_State):
    """One threshold as rolled when the run began: its challenge, the variant of each part, the
    conditions there, the rumours the crew heard about it before arriving, and the resting place
    the road brings them to before it, if any (`run.roll` decides where)."""

    challenge: Id
    rolled: RolledParts
    conditions: tuple[Id, ...]
    rumours: tuple[Id, ...] = ()
    rest: Id | None = None


class CrewState(_State):
    """One crew member as the run stands: the item they hold, the wound cards they hold
    unscarred, their scars, and the threshold they were lost at."""

    member: Id
    item: Id | None = None
    wounds: tuple[Id, ...] = ()
    scars: tuple[Id, ...] = ()
    lost_at: int | None = None

    @property
    def walking(self) -> bool:
        return self.lost_at is None


# --- a resting place on the road -----------------------------------------------------------------
# Each action taken records its action's id and the item paid for it, a spare or a walker's
# (None for an action that costs nothing); its kind is its action's, copied so a record reads
# without the content.


class TradeTaken(_State):
    """A trade taken: what it gained is its action's `gains`."""

    kind: Literal["trade"] = "trade"
    action: Id
    paid: Id | None = None


class ReconTaken(_State):
    """A recon taken: what it revealed is on the run, in `face_up` and `clues` under its id."""

    kind: Literal["recon"] = "recon"
    action: Id
    paid: Id | None = None


class TendTaken(_State):
    """A tend taken: each (member, wound card) it turned into its scar."""

    kind: Literal["tend"] = "tend"
    action: Id
    paid: Id | None = None
    healed: tuple[tuple[Id, Id], ...]


class LearnTaken(_State):
    """A learn taken: the rite or custom the crew learned."""

    kind: Literal["learn"] = "learn"
    action: Id
    paid: Id | None = None
    learned: Id


TakenAction = Annotated[
    TradeTaken | ReconTaken | TendTaken | LearnTaken, Field(discriminator="kind")
]


class RestStop(_State):
    """The crew's visit to a resting place before a threshold: the place, and the actions taken
    there in order. `closed` once the crew set out from it and the threshold was left untold: Set
    out ends the visit, so it takes no more actions."""

    place: Id
    taken: tuple[TakenAction, ...] = ()
    closed: bool = False


# --- what the crew know of the road ahead (ADR-0031) ---------------------------------------------


class FaceUp(_State):
    """A part of a threshold turned face-up, and the recon action that turned it."""

    threshold: int
    part: SlotName
    action: Id


class KnownClue(_State):
    """A true clue heard about a threshold, and the recon action it was heard at."""

    threshold: int
    clue: Id
    action: Id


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

    @property
    def against_cap(self) -> float:
        """The dollars the cap per run counts: those reported, and an assumed cost for each call
        that reported none."""
        return self.dollars + self.unreported * UNREPORTED_CALL_USD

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
    """A crossed threshold: the visit to the resting place before it, if any, the loadout
    committed, the hook and its subject, the enforced episode, what stood, who was lost, which
    items left and which joined the spares, and the attempts and spend it took. The episode is the
    judge's answer form, so a change to that form reaches the stored runs (`arbiter.episode`)."""

    index: int
    challenge: Id
    rest: RestStop | None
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
    """One run: its id (a uuid4 hex), the world it is played in (its folder's name), the seed every
    random choice draws from, the hash of the content it was rolled on, the road, the index of the
    next threshold, the crew, the spare items, the rites and customs the crew know, the resting
    place the crew stand at before the next threshold (None between rests), what recon revealed of
    the road ahead (parts face-up and clues heard, by threshold), the crossed thresholds, the spend,
    and its end."""

    id: str
    # Left out of the stored run where it is the world of the runs that name none, so a server from
    # before runs named their world, which refuses a field it does not know, still reads it.
    world: str = Field(
        default=WORLD_OF_UNNAMED_RUNS, exclude_if=lambda world: world == WORLD_OF_UNNAMED_RUNS
    )
    seed: int
    content_hash: str
    created: datetime
    road: tuple[ThresholdRoll, ...]
    position: int = 0
    crew: tuple[CrewState, ...]
    spares: tuple[Id, ...] = ()
    rites: tuple[Id, ...] = ()
    customs: tuple[Id, ...] = ()
    rest: RestStop | None = None
    face_up: tuple[FaceUp, ...] = ()
    clues: tuple[KnownClue, ...] = ()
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

    def face_up_at(self, index: int) -> tuple[FaceUp, ...]:
        """The parts of threshold `index` recon turned face-up, in the order turned."""
        return tuple(face for face in self.face_up if face.threshold == index)

    def face_down_at(self, index: int) -> tuple[SlotName, ...]:
        """The parts of threshold `index` still face-down, in slot order."""
        up = {face.part for face in self.face_up_at(index)}
        return tuple(slot for slot in SLOT_NAMES if slot not in up)

    def clues_at(self, index: int) -> tuple[KnownClue, ...]:
        """The clues recon heard of threshold `index`, in the order heard."""
        return tuple(known for known in self.clues if known.threshold == index)
