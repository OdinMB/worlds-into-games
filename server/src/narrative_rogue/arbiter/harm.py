"""The server's harm rules: each turn's budget, the catastrophe rule, the wound caps, and Lost.

The server, not the arbiter, enforces these (concept/decisions.md: "Harm budget per turn" and
"Run end"). The numbers are module constants, to be tuned by simulation:

- A turn's harm to the crew follows its outcome: none for success or triumph, at most one step
  for mixed, two for setback. One harm step is one wound or one item lost; each consequence
  kind's steps come from the content.
- A catastrophe turn stands only when its `cause` matches a fired liability of a forward member
  who has that source, with `crosses_forbids` true. Otherwise it becomes a setback, and an overall
  catastrophe with no such turn becomes a setback too.
- The member cited by a valid catastrophe takes that turn's harm outside the budget and both
  wound caps, and those wounds do not count toward the crew cap; everyone else keeps a setback's
  budget in that turn. This is the plan's reading of "lifts the cap, for the cited member only".
- Per encounter, a member takes at most one new wound when two or more step forward (a lone
  member has no per-member cap), and the crew at most two.
- The earliest harm is kept and the latest dropped: turn order, then list order.
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from types import MappingProxyType

from narrative_rogue.arbiter.corrections import Correction
from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.episode import (
    Cause,
    Consequence,
    Episode,
    FiredLiability,
    Grade,
    TurnJudgement,
)
from narrative_rogue.arbiter.setup import WOUNDS_TO_LOSE

__all__ = [
    "MAX_NEW_WOUNDS_FOR_CREW",
    "MAX_NEW_WOUNDS_PER_MEMBER",
    "TURN_HARM_BUDGET",
    "WOUNDS_TO_LOSE",
    "clamp_harm",
    "members_lost",
]

# Harm steps one turn may do to the crew, by its outcome. In a valid catastrophe turn this is the
# budget of everyone but the cited member.
TURN_HARM_BUDGET: Mapping[Grade, int] = MappingProxyType(
    {
        Grade.triumph: 0,
        Grade.success: 0,
        Grade.mixed: 1,
        Grade.setback: 2,
        Grade.catastrophe: 2,
    }
)
# New wounds one member may take in an encounter when two or more step forward.
MAX_NEW_WOUNDS_PER_MEMBER = 1
# New wounds the whole crew may take in an encounter, the cited member's in a valid catastrophe
# not counted.
MAX_NEW_WOUNDS_FOR_CREW = 2


def clamp_harm(episode: Episode, encounter: Encounter) -> tuple[Episode, list[Correction]]:
    """The episode with its harm inside the rules, and one correction per change.

    Takes the episode after `enforce`'s reference checks, so every consequence names a known
    kind, a forward member and a valid card or carried item, and every fired liability left is
    one the arbiter was allowed to cite.
    """
    judgement = episode.judgement
    corrections: list[Correction] = []
    turns: list[TurnJudgement] = []
    cited: list[str | None] = []
    for index, turn in enumerate(judgement.turns):
        member = _cited_member(turn, judgement.fired_liabilities, encounter)
        if turn.outcome is Grade.catastrophe and member is None:
            turn = turn.model_copy(update={"outcome": Grade.setback})
            corrections.append(
                Correction(
                    "catastrophe_downgraded",
                    f"judgement.turns[{index}].outcome",
                    f"turn {index + 1}'s catastrophe has no valid cause; judged as a setback",
                )
            )
        turns.append(turn)
        cited.append(member)

    grade = judgement.grade
    if grade is Grade.catastrophe and all(member is None for member in cited):
        grade = Grade.setback
        corrections.append(
            Correction(
                "catastrophe_downgraded",
                "judgement.grade",
                "an overall catastrophe needs a turn with a valid catastrophe; graded setback",
            )
        )

    ledger = _WoundLedger(encounter)
    clamped_turns: list[TurnJudgement] = []
    for index, (turn, member) in enumerate(zip(turns, cited, strict=True)):
        consequences = _clamp_turn(turn, index, member, encounter, ledger, corrections)
        clamped_turns.append(turn.model_copy(update={"consequences": consequences}))

    if not corrections:
        return episode, []
    clamped = judgement.model_copy(update={"turns": tuple(clamped_turns), "grade": grade})
    return episode.model_copy(update={"judgement": clamped}), corrections


def members_lost(encounter: Encounter, episode: Episode) -> tuple[str, ...]:
    """The members Lost after the encounter: those whose held unscarred wounds plus the new
    wounds the episode gives them reach `WOUNDS_TO_LOSE`. Scars never count. Pass the clamped
    episode; the arbiter never decides who is lost."""
    new = Counter(
        consequence.member
        for turn in episode.judgement.turns
        for consequence in turn.consequences
        if _is_wound(consequence, encounter)
    )
    return tuple(
        member.id
        for member in (*encounter.forward, *encounter.back_row)
        if len(member.wound_ids) + new[member.id] >= WOUNDS_TO_LOSE
    )


# --- the catastrophe rule -------------------------------------------------------------------------


def _cited_member(
    turn: TurnJudgement, liabilities: Sequence[FiredLiability], encounter: Encounter
) -> str | None:
    """The member a valid catastrophe turn cites; None for any other turn, an invalid
    catastrophe included."""
    if turn.outcome is not Grade.catastrophe or turn.cause is None:
        return None
    return turn.cause.member if _is_valid_cause(turn.cause, liabilities, encounter) else None


def _is_valid_cause(
    cause: Cause, liabilities: Sequence[FiredLiability], encounter: Encounter
) -> bool:
    """Whether the cause is a forward member's own source (trait, scar, held wound, or Spent)
    and matches a fired liability that crosses the forbids line."""
    if cause.source not in encounter.liability_sources(cause.member):
        return False
    return any(
        liability.member == cause.member
        and liability.source == cause.source
        and liability.crosses_forbids
        for liability in liabilities
    )


# --- the budget and the caps ----------------------------------------------------------------------


class _WoundLedger:
    """The new wounds kept so far in this encounter, per member and for the crew, outside a valid
    catastrophe's cited member."""

    def __init__(self, encounter: Encounter) -> None:
        self._per_member_cap = not encounter.short_handed
        self._by_member: Counter[str] = Counter()

    def refusal(self, member: str) -> str | None:
        """Why one more wound for `member` breaks a cap, or None if it does not."""
        if self._per_member_cap and self._by_member[member] >= MAX_NEW_WOUNDS_PER_MEMBER:
            return (
                f"each member takes at most {MAX_NEW_WOUNDS_PER_MEMBER} new wound when two or "
                f"more step forward"
            )
        if self._by_member.total() >= MAX_NEW_WOUNDS_FOR_CREW:
            return f"the crew takes at most {MAX_NEW_WOUNDS_FOR_CREW} new wounds per encounter"
        return None

    def add(self, member: str) -> None:
        self._by_member[member] += 1


def _clamp_turn(
    turn: TurnJudgement,
    index: int,
    cited: str | None,
    encounter: Encounter,
    ledger: _WoundLedger,
    corrections: list[Correction],
) -> tuple[Consequence, ...]:
    """The turn's consequences that fit its budget and the wound caps, in order; each dropped
    one is recorded in `corrections`."""
    budget = TURN_HARM_BUDGET[turn.outcome]
    used = 0
    kept: list[Consequence] = []
    for position, consequence in enumerate(turn.consequences):
        where = f"judgement.turns[{index}].consequences[{position}]"
        harm = f"{consequence.kind} ({consequence.card_or_item}) on {consequence.member!r}"
        if consequence.member == cited:
            kept.append(consequence)
            continue
        steps = _steps(consequence, encounter)
        if used + steps > budget:
            corrections.append(
                Correction(
                    "harm_over_budget",
                    where,
                    f"{harm} dropped: a {turn.outcome} turn allows {budget} harm step(s)",
                )
            )
            continue
        wound = _is_wound(consequence, encounter)
        refusal = ledger.refusal(consequence.member) if wound else None
        if refusal is not None:
            corrections.append(Correction("wound_cap", where, f"{harm} dropped: {refusal}"))
            continue
        kept.append(consequence)
        used += steps
        if wound:
            ledger.add(consequence.member)
    return tuple(kept)


def _steps(consequence: Consequence, encounter: Encounter) -> int:
    kind = encounter.consequence_kind(consequence.kind)
    if kind is None:
        raise ValueError(
            f"unknown consequence kind {consequence.kind!r}: run enforce before clamp_harm"
        )
    return kind.steps


def _is_wound(consequence: Consequence, encounter: Encounter) -> bool:
    kind = encounter.consequence_kind(consequence.kind)
    return kind is not None and kind.takes == "wound-card"
