"""Writes a legal episode for an encounter without a model, each turn ending inside a case's
expectation where it legally can: what the fake arbiter answers, so a dry run exercises the real
resolution path end to end.

Seeded through the `random.Random` passed in, and deterministic: everything drawn from an
unordered set is sorted first. Every id comes from the encounter and every count is inside
`enforce`'s limits. Each turn's pick is the fake's ledger's (`evals.fake_picks`), legal under the
server's consequence rules, and the facts follow it, so `enforce` makes no correction and every
pick stands:

- `acted` is the pick's member, or else a forward member chosen by seed; turn 1 adds every other
  forward member, since every forward member acts in turn 1;
- a grave pick fires a cost of its member's that may cross (`PickLedger.crossing_costs`),
  crossing the forbids, since a grave stands only on the crossing claimed; the costs a turn
  touches, a bad pick's acting member's and `spent` for a
  member who arrived Spent and acts, fire most of the time, by seed (`TOUCHED_COST_FIRES`): a
  touched weakness is likely to show, and whether it does is the arbiter's judgement (the owner's
  reading, concept/decisions.md, 2026-11-24); a kept rest ends `spent` for good;
- the ask is unmet until the first good turn, and met from that turn on, unless the price of the
  ask unmet at the end was picked before (`PickLedger.ask_met_after`);
- the pieces that acted in a good turn help and the others hinder, one of the helpers decisive
  when any turn is good.

Two faults turn the episode into shapes the server must handle: one it cannot repair, and one
grave pick without its cause, which the grave rule drops.
"""

import random
from collections.abc import Sequence

from narrative_rogue.arbiter.encounter import CREW_ACTOR, SPENT, Encounter, ForwardMember
from narrative_rogue.arbiter.episode import (
    Aftermath,
    Ask,
    Beat,
    DebriefLine,
    Episode,
    FiredLiability,
    Judgement,
    PieceEffect,
    PieceJudgement,
    Turn,
    TurnJudgement,
)
from narrative_rogue.evals.fake_picks import FakePick, PickLedger
from narrative_rogue.evals.picks import PickKind, TurnExpectation

__all__ = ["TOUCHED_COST_FIRES", "with_invented_actor", "with_uncaused_grave", "write_episode"]

_BEATS_PER_TURN = (1, 3)
# How often a cost the turn touches fires: a Spent member who acts, a bad pick's acting member.
TOUCHED_COST_FIRES = 0.75


def write_episode(
    encounter: Encounter, expect: Sequence[TurnExpectation], rng: random.Random
) -> Episode:
    """A legal episode for `encounter` whose turns end inside `expect`, one expectation per turn,
    wherever a pick there is legal, and with none where none is."""
    judged = _judged_turns(encounter, expect, rng)
    judgement = Judgement(
        pieces=_pieces(encounter, judged, rng),
        spent_on_ask=(),
        turns=tuple(turn for turn, _ in judged),
        deciding=("The crew's choices decided how each turn ended.",),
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


def _judged_turns(
    encounter: Encounter, expect: Sequence[TurnExpectation], rng: random.Random
) -> list[tuple[TurnJudgement, PickKind]]:
    """Each turn's judgement and the kind of its pick, in turn order: the pick the ledger chooses
    inside the turn's expectation, and the facts that follow from it. The ask is met from the
    first good turn on, and stays met."""
    ledger = PickLedger(encounter)
    judged: list[tuple[TurnJudgement, PickKind]] = []
    for number, expectation in enumerate(expect, start=1):
        pick = ledger.choose(expectation, rng)
        met = ledger.ask_met_after(pick)
        judged.append(_turn_judgement(encounter, ledger, pick, number, met, rng))
        ledger.keep(pick)
    return judged


def _turn_judgement(
    encounter: Encounter,
    ledger: PickLedger,
    pick: FakePick | None,
    number: int,
    met: bool,
    rng: random.Random,
) -> tuple[TurnJudgement, PickKind]:
    """Turn `number` (1-3) ending with `pick`, and its kind; the costs it fires read from `ledger`
    before the pick is kept, so a rest's own turn may still fire Spent."""
    kind = pick.kind if pick else PickKind.none
    member_target = pick.target if pick and pick.entry.falls_on == "member" else None
    actor = member_target or rng.choice(encounter.forward).id
    acted = _acted(encounter, actor, number)
    judged = TurnJudgement(
        summary="The crew meet the threshold.",
        acted=acted,
        fired=_fired(ledger, actor, acted, kind, rng),
        ask=Ask.met if met else Ask.unmet,
        consequence=pick.entry.id if pick else None,
        target=pick.target if pick else None,
        reason=f"The turn's facts earn {pick.entry.id}." if pick else "Nothing listed is earned.",
    )
    return judged, kind


def _acted(encounter: Encounter, actor: str, number: int) -> tuple[str, ...]:
    """The members acting in turn `number`: the actor, and in turn 1 every other forward member
    after them, in forward order."""
    if number != 1:
        return (actor,)
    return (actor, *(member.id for member in encounter.forward if member.id != actor))


def _fired(
    ledger: PickLedger,
    actor: str,
    acted: Sequence[str],
    kind: PickKind,
    rng: random.Random,
) -> tuple[FiredLiability, ...]:
    """The pick's own cost (`_pick_cost`), then `spent` for each acting member still Spent whose
    Spent that cost is not already, each touched Spent showing by seed (`_shows`)."""
    own = _pick_cost(ledger, actor, kind, rng)
    named = {(liability.member, liability.source) for liability in own}
    spent = tuple(
        FiredLiability(
            member=member,
            source=SPENT,
            crosses_forbids=False,
            reason="Slow and clumsy, they lag a step behind the others.",
        )
        for member in acted
        if SPENT in ledger.costs(member) and (member, SPENT) not in named and _shows(rng)
    )
    return (*own, *spent)


def _shows(rng: random.Random) -> bool:
    """Whether a cost the turn touches fires: most of the time, by seed. A touched weakness is
    likely to show, and whether it does is the arbiter's judgement (the owner's reading,
    concept/decisions.md, 2026-11-24)."""
    return rng.random() < TOUCHED_COST_FIRES


def _pick_cost(
    ledger: PickLedger, member: str, kind: PickKind, rng: random.Random
) -> tuple[FiredLiability, ...]:
    """For a grave pick, a cost of its member's that may cross the forbids, written crossing (the
    ledger picks a grave only for a member with one, and a grave stands only on the crossing
    claimed); for a bad pick, a cost of the acting member's that does not, when they have one and
    it shows (`_shows`); nothing for a good turn or one with none."""
    crosses = kind is PickKind.grave
    costs = ledger.crossing_costs(member) if crosses else ledger.costs(member)
    if kind not in (PickKind.grave, PickKind.bad) or not costs:
        return ()
    if not crosses and not _shows(rng):
        return ()
    return (
        FiredLiability(
            member=member,
            source=rng.choice(costs),
            crosses_forbids=crosses,
            reason="The cost made them break what is forbidden." if crosses else "A cost fired.",
        ),
    )


def _pieces(
    encounter: Encounter, judged: Sequence[tuple[TurnJudgement, PickKind]], rng: random.Random
) -> tuple[PieceJudgement, ...]:
    """Every committed piece: those that acted in a good turn help, one of them decisive, and the
    others hinder."""
    committed = [
        *(member.id for member in encounter.forward),
        *(item.id for member in encounter.forward for item in member.items),
        *([encounter.rite.id] if encounter.rite else []),
        *(custom.id for custom in encounter.customs),
    ]
    helping = sorted(
        {piece for turn, kind in judged if kind is PickKind.good for piece in turn.acted}
    )
    decisive = rng.choice(helping) if helping else None

    def effect(piece: str) -> PieceEffect:
        if piece == decisive:
            return PieceEffect.decisive
        return PieceEffect.helps if piece in helping else PieceEffect.hinders

    return tuple(
        PieceJudgement(piece=piece, effect=effect(piece), reason=f"It {effect(piece)} here.")
        for piece in committed
    )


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


def with_uncaused_grave(episode: Episode, encounter: Encounter) -> Episode:
    """The episode with its first turn ending on a grave entry from the list, on a target the
    entry may fall on, but without a cost of that target's crossing the forbids in that turn: the
    server's grave rule must drop it. The first turn has no earlier pick for it to clash with,
    and the later turns only gain room from its drop."""
    spent = frozenset(episode.judgement.spent_on_ask)
    grave = next(
        (
            (entry, target)
            for entry in encounter.consequences
            if entry.severity == "grave"
            for target in sorted(encounter.targets_for(entry, spent))
        ),
        None,
    )
    if grave is None:
        raise ValueError("the encounter has no grave entry with a target to pick without cause")
    entry, target = grave
    turns = list(episode.judgement.turns)
    first = turns[0]
    uncaused = tuple(f for f in first.fired if not (f.member == target and f.crosses_forbids))
    turns[0] = first.model_copy(
        update={"consequence": entry.id, "target": target, "fired": uncaused}
    )
    judgement = episode.judgement.model_copy(update={"turns": tuple(turns)})
    return episode.model_copy(update={"judgement": judgement})
