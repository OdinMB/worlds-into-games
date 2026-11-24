"""Writes a legal episode for an encounter without a model, graded inside a band: what the fake
arbiter answers, so a dry run exercises the real resolution path end to end.

Seeded through the `random.Random` passed in, and deterministic: everything drawn from an
unordered set is sorted first. Every id comes from the encounter, every count is inside
`enforce`'s limits, and the harm fits each turn's budget and the wound caps, so `enforce` makes
no correction and the grade stays where it was drawn. Two faults turn the episode into the shapes
the server must handle: one it cannot repair, and one over the harm budget.
"""

import random
from collections import Counter

from narrative_rogue.arbiter.encounter import CREW_ACTOR, Encounter, ForwardMember
from narrative_rogue.arbiter.episode import (
    Aftermath,
    Beat,
    Cause,
    Consequence,
    DebriefLine,
    Episode,
    FiredLiability,
    Grade,
    Judgement,
    PieceEffect,
    PieceJudgement,
    Turn,
    TurnJudgement,
)
from narrative_rogue.arbiter.harm import (
    MAX_NEW_WOUNDS_FOR_CREW,
    MAX_NEW_WOUNDS_PER_MEMBER,
    TURN_HARM_BUDGET,
)
from narrative_rogue.content.models import ConsequenceKind

__all__ = ["grades_in", "with_harm_over_budget", "with_invented_actor", "write_episode"]

# What each piece may have done, by the overall grade; success and triumph also get one decisive.
_EFFECTS: dict[Grade, tuple[PieceEffect, ...]] = {
    Grade.triumph: (PieceEffect.helps, PieceEffect.neutral),
    Grade.success: (PieceEffect.helps, PieceEffect.neutral),
    Grade.mixed: (PieceEffect.helps, PieceEffect.neutral, PieceEffect.hinders),
    Grade.setback: (PieceEffect.neutral, PieceEffect.hinders),
    Grade.catastrophe: (PieceEffect.hinders, PieceEffect.backfires),
}
_BEATS_PER_TURN = (1, 3)


def grades_in(band: tuple[Grade, Grade]) -> list[Grade]:
    """The grades from `band`'s low to its high end, worst first."""
    low, high = band
    return [grade for grade in Grade if low.ordinal <= grade.ordinal <= high.ordinal]


def write_episode(
    encounter: Encounter, band: tuple[Grade, Grade], rng: random.Random
) -> Episode:
    """A legal episode for `encounter` whose grade is drawn from `band`."""
    grade = rng.choice(grades_in(band))
    member = rng.choice(encounter.forward)
    liabilities = _liabilities(encounter, member, grade, rng)
    # A catastrophe is caused by its only fired liability, which crosses the forbids line.
    cited = member if grade is Grade.catastrophe else None
    cause = Cause(member=member.id, source=liabilities[0].source) if cited else None
    harm = _Harm(encounter, rng)
    turns = tuple(
        TurnJudgement(
            outcome=outcome,
            summary=f"A {outcome} turn for the crew.",
            cause=cause if outcome is Grade.catastrophe else None,
            consequences=harm.for_turn(outcome, cited),
        )
        for outcome in _outcomes(grade, rng)
    )
    judgement = Judgement(
        pieces=_pieces(encounter, grade, rng),
        spent_on_ask=(),
        fired_liabilities=tuple(liabilities),
        turns=turns,
        grade=grade,
        deciding=(f"The crew's choices made it a {grade}.",),
    )
    return Episode(
        judgement=judgement,
        turns=tuple(_story_turn(encounter, number, rng) for number in (1, 2, 3)),
        aftermath=Aftermath(
            epilogue="The road goes on beyond the threshold.",
            picture=encounter.main_plate,
            debrief=tuple(
                DebriefLine(member=member.id, line=f"{member.crew.name} has a word to say.")
                for member in encounter.forward
            ),
        ),
    )


# --- the judgement --------------------------------------------------------------------------------


def _outcomes(grade: Grade, rng: random.Random) -> tuple[Grade, Grade, Grade]:
    """Three turn outcomes ending on the overall grade; only a catastrophe has a catastrophe
    turn."""
    if grade is Grade.catastrophe:
        earlier: list[Grade] = [Grade.setback, Grade.mixed]
    else:
        earlier = [
            other
            for other in Grade
            if other is not Grade.catastrophe and abs(other.ordinal - grade.ordinal) <= 1
        ]
    return (rng.choice(earlier), rng.choice(earlier), grade)


def _liabilities(
    encounter: Encounter, member: ForwardMember, grade: Grade, rng: random.Random
) -> list[FiredLiability]:
    """For a catastrophe, the member's one cost that crossed the forbids line; for a mixed or
    worse, sometimes a cost of theirs that fired without crossing it."""
    if grade is Grade.catastrophe:
        crosses = True
    elif grade.ordinal <= Grade.mixed.ordinal and rng.random() < 0.5:
        crosses = False
    else:
        return []
    return [
        FiredLiability(
            member=member.id,
            source=rng.choice(sorted(encounter.liability_sources(member.id))),
            crosses_forbids=crosses,
            reason=f"{member.crew.name}'s cost fired.",
        )
    ]


def _pieces(encounter: Encounter, grade: Grade, rng: random.Random) -> tuple[PieceJudgement, ...]:
    committed = [
        *(member.id for member in encounter.forward),
        *(item.id for member in encounter.forward for item in member.items),
        *([encounter.rite.id] if encounter.rite else []),
        *(custom.id for custom in encounter.customs),
    ]
    effects = [rng.choice(_EFFECTS[grade]) for _ in committed]
    if grade.ordinal >= Grade.success.ordinal:
        effects[rng.randrange(len(committed))] = PieceEffect.decisive
    return tuple(
        PieceJudgement(piece=piece, effect=effect, reason=f"It was {effect} here.")
        for piece, effect in zip(committed, effects, strict=True)
    )


class _Harm:
    """Hands out harm that fits each turn's budget and the encounter's wound caps."""

    def __init__(self, encounter: Encounter, rng: random.Random) -> None:
        self._encounter = encounter
        self._rng = rng
        self._wound = _kind(encounter, "wound-card")
        self._item = _kind(encounter, "item")
        self._lost: set[str] = set()
        self._wounds: Counter[str] = Counter()

    def for_turn(self, outcome: Grade, cited: ForwardMember | None) -> tuple[Consequence, ...]:
        if outcome is Grade.catastrophe:
            # The cited member's harm is outside every limit; others take none in this turn.
            wound = self._wound_on(cited) if cited else None
            return (wound,) if wound else ()
        budget = TURN_HARM_BUDGET[outcome]
        wanted = self._rng.randint(0, budget)
        used = 0
        taken: list[Consequence] = []
        while used < wanted:
            options = self._options(budget - used)
            if not options:
                break
            consequence, steps = self._rng.choice(options)
            self._take(consequence)
            taken.append(consequence)
            used += steps
        return tuple(taken)

    def _options(self, room: int) -> list[tuple[Consequence, int]]:
        options: list[tuple[Consequence, int]] = []
        for member in self._encounter.forward:
            item_kind = self._item
            if item_kind and item_kind.steps <= room:
                options += [
                    (
                        Consequence(kind=item_kind.id, member=member.id, card_or_item=item.id),
                        item_kind.steps,
                    )
                    for item in member.items
                    if item.id not in self._lost
                ]
            wound = self._wound_on(member)
            if wound and self._wound and self._wound.steps <= room and self._wound_fits(member.id):
                options.append((wound, self._wound.steps))
        return options

    def _wound_fits(self, member: str) -> bool:
        if not self._encounter.short_handed and self._wounds[member] >= MAX_NEW_WOUNDS_PER_MEMBER:
            return False
        return self._wounds.total() < MAX_NEW_WOUNDS_FOR_CREW

    def _wound_on(self, member: ForwardMember) -> Consequence | None:
        """A wound card for `member`, one they do not hold where there is one; None when the
        encounter hands out no wounds."""
        cards = [card.id for card in self._encounter.wound_cards]
        if self._wound is None or not cards:
            return None
        fresh = [card for card in cards if card not in member.wound_ids]
        card = self._rng.choice(fresh or cards)
        return Consequence(kind=self._wound.id, member=member.id, card_or_item=card)

    def _take(self, consequence: Consequence) -> None:
        if self._item and consequence.kind == self._item.id:
            self._lost.add(consequence.card_or_item)
        else:
            self._wounds[consequence.member] += 1


def _kind(encounter: Encounter, takes: str) -> ConsequenceKind | None:
    return next((kind for kind in encounter.consequence_kinds if kind.takes == takes), None)


# --- the story ------------------------------------------------------------------------------------


def _story_turn(encounter: Encounter, number: int, rng: random.Random) -> Turn:
    beats = [_challenge_beat(encounter, number, rng)] if number == 1 else []
    beats += [_beat(encounter, number, rng) for _ in range(rng.randint(*_BEATS_PER_TURN))]
    return Turn(title=f"The {('first', 'second', 'third')[number - 1]} turn", beats=tuple(beats))


def _beat(encounter: Encounter, number: int, rng: random.Random) -> Beat:
    actors: list[ForwardMember | str] = [*encounter.forward, encounter.challenge.id, CREW_ACTOR]
    actor = rng.choice(actors)
    if isinstance(actor, ForwardMember):
        return _member_beat(encounter, actor, number, rng)
    if actor == CREW_ACTOR:
        return _crew_beat(encounter, number, rng)
    return _challenge_beat(encounter, number, rng)


def _member_beat(
    encounter: Encounter, member: ForwardMember, number: int, rng: random.Random
) -> Beat:
    item = rng.choice([None, *member.items])
    portrait = member.crew.picture.id
    pictures = (portrait, item.picture.id) if item and rng.random() < 0.5 else (portrait,)
    return Beat(
        actor=member.id,
        action="steps up",
        target=rng.choice([None, encounter.challenge.id]),
        item=item.id if item else None,
        lights=(member.id, item.id) if item else (member.id,),
        line=f"{member.crew.name} steps up.",
        pictures=pictures,
        close_up=item.id if item and number == 3 else None,
    )


def _crew_beat(encounter: Encounter, number: int, rng: random.Random) -> Beat:
    vows = [*([encounter.rite.id] if encounter.rite else []), *(c.id for c in encounter.customs)]
    return Beat(
        actor=CREW_ACTOR,
        action="holds together",
        target=None,
        item=None,
        lights=tuple(vows[: rng.randint(0, len(vows))]),
        line="The crew keep to their ways.",
        pictures=_pictures(encounter, number, rng),
        close_up=None,
    )


def _challenge_beat(encounter: Encounter, number: int, rng: random.Random) -> Beat:
    return Beat(
        actor=encounter.challenge.id,
        action="moves",
        target=rng.choice([None, CREW_ACTOR, *sorted(encounter.forward_ids)]),
        item=None,
        lights=(),
        line=f"{encounter.challenge.name} makes its move.",
        pictures=_pictures(encounter, number, rng),
        close_up=None,
    )


def _pictures(encounter: Encounter, number: int, rng: random.Random) -> tuple[str, ...]:
    """The main plate, sometimes with one more picture allowed in this turn."""
    main = encounter.main_plate
    others = [
        picture.id
        for picture in encounter.pictures
        if picture.id != main and number in picture.turns
    ]
    return (main, rng.choice(others)) if others and rng.random() < 0.5 else (main,)


# --- faults ---------------------------------------------------------------------------------------


def with_invented_actor(episode: Episode, encounter: Encounter) -> Episode:
    """The episode with every beat of turn 2 acted by someone the encounter does not have:
    `enforce` drops them all, and a turn left without beats cannot be repaired."""
    stranger = "a-stranger-on-the-road"
    while stranger in encounter.actor_ids:
        stranger += "-again"
    turns = list(episode.turns)
    turns[1] = turns[1].model_copy(
        update={"beats": tuple(b.model_copy(update={"actor": stranger}) for b in turns[1].beats)}
    )
    return episode.model_copy(update={"turns": tuple(turns)})


def with_harm_over_budget(episode: Episode, encounter: Encounter) -> Episode:
    """The episode with its first turn judged a success that still does harm, which the server's
    harm rules must cut."""
    member = encounter.forward[0]
    wound, item = _kind(encounter, "wound-card"), _kind(encounter, "item")
    if wound and encounter.wound_cards:
        kind, named = wound.id, encounter.wound_cards[0].id
    elif item and member.items:
        kind, named = item.id, member.items[0].id
    else:
        raise ValueError("the encounter offers no harm to put over budget")
    judged = list(episode.judgement.turns)
    harm = Consequence(kind=kind, member=member.id, card_or_item=named)
    judged[0] = judged[0].model_copy(update={"outcome": Grade.success, "consequences": (harm,)})
    return episode.model_copy(
        update={"judgement": episode.judgement.model_copy(update={"turns": tuple(judged)})}
    )
