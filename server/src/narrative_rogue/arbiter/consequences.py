"""The server's rules for what a turn's consequence pick may do, and what the kept picks come to.

The server, not the arbiter, enforces these (concept/decisions.md: "Consequences per step, no
grade" and "Run end"). They read the episode after `enforce`'s reference checks, so every pick
left names an entry on the encounter's list and a target `Encounter.targets_for` allows it, and
every fired cost left is one its member could have fired. Turn by turn, in order:

- Fresh at once, as `stale_spent`: a `rest` kept in an earlier turn ended its member's Spent, so
  a `spent` that turn's fired costs list for them is dropped before anything below reads them. The
  rest's own turn may still list it. A stale state, not an invention: the bake-off counts it apart
  (ADR-0011).
- Once per encounter, as `invalid_consequence`: an entry kept in an earlier turn, an `item-lost`
  on an item already lost, a `rest` on a member an earlier rest made fresh, a wound whose card
  its member took in an earlier turn (`Encounter.targets_for` checks only the cards held going
  in, and two entries may lay the same card), and any pick on a member already Lost by an
  earlier turn (taken by a grave `lost`, or wounded up to `WOUNDS_TO_LOSE`) are dropped.
- The ask, as `invalid_consequence`: an entry that needs the ask met (`ConsequenceEntry.ask`)
  stands only on a turn whose recorded ask is met, or on an earlier turn when the last turn's ask
  is met and every later turn has its pick (the prompt moves an entry about how the encounter
  ends back to the latest turn left without one); one that is the price of the ask unmet at the
  end stands only on a turn whose ask is unmet, with the last turn's unmet too. The tag is an
  authored fact about the entry, and the check holds the arbiter to its own recorded ask: the
  2026-11-24 15:33 luna-low run picked six such entries against it (ADR-0008, ADR-0013).
- The grave rule: a grave pick stands only when the same turn's fired costs hold one of its
  target's that the arbiter itself claims crosses the forbids. Otherwise it is dropped as
  `grave_without_cause`, and the turn ends with none: the server never puts another entry in its
  place. Whether a cost could cross, and with what, is the arbiter's judgement; the server holds
  no table of it (ADR-0013).
- The wound caps, as `wound_cap`: a bad wound is dropped past one new wound per member when two
  or more step forward (a lone member has no per-member cap), or past two for the crew. A grave
  wound is outside both caps and does not count toward the crew's.

A dropped pick clears its consequence and its target, and never counts as picked, so only the
picks kept end a Spent. What the kept picks have used up, and the rules above but the grave one,
live in `PickStanding`, which the bake-off's fake arbiter asks too (`evals.fake_picks`), so the
two cannot disagree. The numbers are module constants, to be tuned by simulation.
"""

from collections import Counter
from dataclasses import dataclass

from narrative_rogue.arbiter.corrections import Correction, CorrectionKind
from narrative_rogue.arbiter.encounter import SPENT, Encounter
from narrative_rogue.arbiter.episode import Ask, Episode, Judgement, TurnJudgement
from narrative_rogue.arbiter.setup import WOUNDS_TO_LOSE
from narrative_rogue.content.models import ConsequenceEntry

__all__ = [
    "MAX_NEW_WOUNDS_FOR_CREW",
    "MAX_NEW_WOUNDS_PER_MEMBER",
    "WOUNDS_TO_LOSE",
    "AppliedConsequence",
    "PickStanding",
    "applied_consequences",
    "applied_from_judgement",
    "clamp_consequences",
    "clamp_judgement",
    "members_lost",
    "members_lost_by_judgement",
]

# New bad wounds one member may take in an encounter when two or more step forward.
MAX_NEW_WOUNDS_PER_MEMBER = 1
# New bad wounds the whole crew may take in an encounter; a grave wound is not counted.
MAX_NEW_WOUNDS_FOR_CREW = 2


@dataclass(frozen=True)
class AppliedConsequence:
    """A consequence that stands: the turn it ends (1-3), its entry, and what it falls on (None
    for an entry on the caravan)."""

    turn: int
    entry: ConsequenceEntry
    target: str | None


def clamp_consequences(
    episode: Episode, encounter: Encounter
) -> tuple[Episode, list[Correction]]:
    """The episode with every pick inside the rules, and one correction per pick dropped.

    Takes the episode after `enforce`'s reference checks; a pick off the encounter's list raises
    `ValueError`. The rules read only the judgement (`clamp_judgement`).
    """
    judgement, corrections = clamp_judgement(episode.judgement, encounter)
    if not corrections:
        return episode, []
    return episode.model_copy(update={"judgement": judgement}), corrections


def clamp_judgement(
    judgement: Judgement, encounter: Encounter
) -> tuple[Judgement, list[Correction]]:
    """The judgement with every pick inside the rules, and one correction per pick dropped: what
    `clamp_consequences` does within an episode, for a judgement read before its story, as while
    streaming (`arbiter.live_episode`)."""
    standing = PickStanding(encounter)
    corrections: list[Correction] = []
    turns: list[TurnJudgement] = []
    final_ask = judgement.turns[-1].ask
    picked = [turn.consequence is not None for turn in judgement.turns]
    for index, turn in enumerate(judgement.turns):
        turn = _without_ended_spent(turn, index, standing, corrections)
        entry = _entry_of(turn, encounter)
        ask = _AskRecord(turn.ask, final_ask, later_turns_picked=all(picked[index + 1 :]))
        refusal = _refusal(entry, turn, ask, standing) if entry else None
        if entry is None:
            turns.append(turn)
        elif refusal is not None:
            kind, reason = refusal
            corrections.append(
                Correction(
                    kind,
                    f"judgement.turns[{index}].consequence",
                    f"{entry.id!r} on {turn.target!r} dropped: {reason}",
                )
            )
            turns.append(turn.model_copy(update={"consequence": None, "target": None}))
        else:
            standing.keep(entry, turn.target, index + 1)
            turns.append(turn)
    if not corrections:
        return judgement, []
    return judgement.model_copy(update={"turns": tuple(turns)}), corrections


def applied_consequences(
    encounter: Encounter, episode: Episode
) -> tuple[AppliedConsequence, ...]:
    """One `AppliedConsequence` per turn that ends with a pick, in turn order. Pass the clamped
    episode, so that only the picks that stand are applied."""
    return applied_from_judgement(encounter, episode.judgement)


def applied_from_judgement(
    encounter: Encounter, judgement: Judgement
) -> tuple[AppliedConsequence, ...]:
    """`applied_consequences` for a judgement read before its story; pass the clamped one."""
    return tuple(
        AppliedConsequence(turn=number, entry=entry, target=turn.target)
        for number, turn in enumerate(judgement.turns, start=1)
        if (entry := _entry_of(turn, encounter)) is not None
    )


def members_lost(encounter: Encounter, episode: Episode) -> tuple[str, ...]:
    """The members Lost after the encounter, in roster order (forward, then the back row): those
    whose held unscarred wounds plus their new wounds, bad or grave, reach `WOUNDS_TO_LOSE`, and
    those a grave `lost` took. Scars never count. Pass the clamped episode; the arbiter never
    decides who is lost."""
    return members_lost_by_judgement(encounter, episode.judgement)


def members_lost_by_judgement(encounter: Encounter, judgement: Judgement) -> tuple[str, ...]:
    """`members_lost` for a judgement read before its story; pass the clamped one."""
    standing = PickStanding(encounter)
    for applied in applied_from_judgement(encounter, judgement):
        standing.keep(applied.entry, applied.target, applied.turn)
    return tuple(
        member.id
        for member in (*encounter.forward, *encounter.back_row)
        if standing.is_lost(member.id)
    )


def _entry_of(turn: TurnJudgement, encounter: Encounter) -> ConsequenceEntry | None:
    """The entry a turn picked, or None for no pick."""
    if turn.consequence is None:
        return None
    entry = encounter.consequence(turn.consequence)
    if entry is None:
        raise ValueError(
            f"{turn.consequence!r} is not on the encounter's consequence list: run enforce "
            f"before the consequence rules"
        )
    return entry


def _without_ended_spent(
    turn: TurnJudgement, index: int, standing: "PickStanding", corrections: list[Correction]
) -> TurnJudgement:
    """The turn without a fired `spent` for a member a rest kept in an earlier turn made fresh;
    each one dropped is recorded in `corrections`."""
    kept = []
    for position, liability in enumerate(turn.fired):
        rested = standing.rested_in(liability.member) if liability.source == SPENT else None
        if rested is None:
            kept.append(liability)
            continue
        corrections.append(
            Correction(
                "stale_spent",
                f"judgement.turns[{index}].fired[{position}]",
                f"dropped: {liability.member!r} rested in turn {rested} and is no longer Spent",
            )
        )
    if len(kept) == len(turn.fired):
        return turn
    return turn.model_copy(update={"fired": tuple(kept)})


@dataclass(frozen=True)
class _AskRecord:
    """What the episode records about the ask around one turn: that turn's ask, the last turn's,
    and whether every later turn ends with a pick, so that this turn is the latest one left
    without one."""

    turn: Ask
    final: Ask
    later_turns_picked: bool


def _refusal(
    entry: ConsequenceEntry, turn: TurnJudgement, ask: _AskRecord, standing: "PickStanding"
) -> tuple[CorrectionKind, str] | None:
    """Why a turn's pick may not stand, and as what, or None if it may: the ask it needs, what
    the standing refuses (once per encounter, then the wound caps), then the grave rule. A grave
    entry is never capped, so the grave rule still reads only picks that pass once per
    encounter."""
    against_the_ask = _against_the_ask(entry, ask)
    if against_the_ask is not None:
        return "invalid_consequence", against_the_ask
    refusal = standing.refusal(entry, turn.target)
    if refusal is None and entry.severity == "grave" and not _has_cause(turn):
        return (
            "grave_without_cause",
            f"no fired cost of {turn.target!r}'s in this turn crosses the forbids",
        )
    return refusal


def _against_the_ask(entry: ConsequenceEntry, ask: _AskRecord) -> str | None:
    """Why the recorded ask rules this entry out, or None if it does not: one that needs the ask
    met on a turn whose ask is unmet, unless the ask is met by the last turn and every later turn
    has its pick (the prompt's rule for an entry about how the encounter ends moves it back to the
    latest turn left without one); or the price of the ask unmet at the end on a turn, or with a
    last turn, whose ask is met."""
    match entry.ask:
        case "met" if ask.turn is not Ask.met and not (
            ask.final is Ask.met and ask.later_turns_picked
        ):
            return "it needs the ask met, and this turn's ask is unmet"
        case "unmet-at-end" if Ask.met in (ask.turn, ask.final):
            return "it is the price of the ask unmet at the end, and the ask is met"
        case _:
            return None


def _has_cause(turn: TurnJudgement) -> bool:
    """Whether the turn's fired costs hold one of its target's that crosses the forbids."""
    return any(
        liability.member == turn.target and liability.crosses_forbids for liability in turn.fired
    )


# --- what the kept picks have used up -------------------------------------------------------------


class PickStanding:
    """What the picks kept so far in one encounter have used up, and whether one more may stand
    by once per encounter and the wound caps: the entries picked, the items lost, the wound cards
    each member took, each member's new wounds (bad or grave; bad alone count toward the caps),
    the members a grave `lost` took, and the members a `rest` made fresh, with its turn (1-3).

    The one home of these rules: `clamp_consequences` and `members_lost` read the arbiter's picks
    through it, and the bake-off's fake arbiter its own. The grave rule is not here, since it
    reads the turn's fired costs.
    """

    def __init__(self, encounter: Encounter) -> None:
        self._encounter = encounter
        self._entries: set[str] = set()
        self._items_lost: set[str] = set()
        self._cards_taken: set[tuple[str, str]] = set()
        self._new_wounds: Counter[str] = Counter()
        self._bad_wounds: Counter[str] = Counter()
        self._taken: set[str] = set()
        self._rested: dict[str, int] = {}

    def refusal(
        self, entry: ConsequenceEntry, target: str | None
    ) -> tuple[CorrectionKind, str] | None:
        """Why this pick may not stand after the picks kept so far, and as what, or None if it
        may: `invalid_consequence` for once per encounter, then `wound_cap`."""
        once = self._once(entry, target)
        if once is not None:
            return "invalid_consequence", once
        capped = self._capped(entry, target)
        if capped is not None:
            return "wound_cap", capped
        return None

    def keep(self, entry: ConsequenceEntry, target: str | None, turn: int) -> None:
        """Record a pick that stands, in `turn` (1-3)."""
        self._entries.add(entry.id)
        if target is None:
            return
        match entry.effect:
            case "item-lost":
                self._items_lost.add(target)
            case "wound":
                self._new_wounds[target] += 1
                if _is_capped(entry):
                    self._bad_wounds[target] += 1
                if entry.card is not None:
                    self._cards_taken.add((target, entry.card))
            case "lost":
                self._taken.add(target)
            case "rest":
                self._rested.setdefault(target, turn)
            case _:
                pass

    def rested_in(self, member_id: str) -> int | None:
        """The turn of the rest that made the member fresh, or None if none has."""
        return self._rested.get(member_id)

    def is_lost(self, member_id: str) -> bool:
        """Whether a grave `lost` took the member, or their held unscarred wounds plus their new
        ones reach `WOUNDS_TO_LOSE`."""
        member = self._encounter.member(member_id)
        held = len(member.wound_ids) if member else 0
        return member_id in self._taken or held + self._new_wounds[member_id] >= WOUNDS_TO_LOSE

    def _once(self, entry: ConsequenceEntry, target: str | None) -> str | None:
        """Why this pick breaks once per encounter, or None if it does not."""
        if entry.id in self._entries:
            return "it was picked in an earlier turn"
        if target is None:
            return None
        if entry.effect == "item-lost" and target in self._items_lost:
            return f"{target!r} is lost already"
        if entry.effect == "rest" and target in self._rested:
            return f"{target!r} rested in turn {self._rested[target]} and is no longer Spent"
        if entry.effect == "wound" and (target, entry.card) in self._cards_taken:
            return f"{target!r} took {entry.card!r} in an earlier turn"
        if entry.falls_on == "member" and self.is_lost(target):
            return f"{target!r} is Lost already"
        return None

    def _capped(self, entry: ConsequenceEntry, target: str | None) -> str | None:
        """Why one more bad wound on `target` breaks a wound cap, or None if it does not or the
        pick is no bad wound."""
        if not _is_capped(entry) or target is None:
            return None
        if not self._encounter.short_handed and (
            self._bad_wounds[target] >= MAX_NEW_WOUNDS_PER_MEMBER
        ):
            return (
                f"each member takes at most {MAX_NEW_WOUNDS_PER_MEMBER} new wound when two or "
                f"more step forward"
            )
        if self._bad_wounds.total() >= MAX_NEW_WOUNDS_FOR_CREW:
            return f"the crew takes at most {MAX_NEW_WOUNDS_FOR_CREW} new wounds per encounter"
        return None


def _is_capped(entry: ConsequenceEntry) -> bool:
    """A bad wound counts toward the wound caps; a grave wound is outside them."""
    return entry.effect == "wound" and entry.severity == "bad"
