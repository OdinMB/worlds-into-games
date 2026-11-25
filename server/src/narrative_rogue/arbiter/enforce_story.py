"""Makes the told story legal for its encounter: the beats, their references and pictures, and
the aftermath. The story half of `arbiter.enforce`, whose docstring lists every correction; the
judgement's half stays there.

A turn's beats are repaired one at a time, in the order sent, by a `TurnRepair`: the whole
episode's `enforce_turn` feeds it every beat of a turn, and the streamed episode
(`arbiter.live_episode`) each beat as it arrives, so the two cannot disagree. For one beat, in
order: its actor given as the challenge's id where it names the challenge's picture, the drop
check, the kept count (a kept beat past `MAX_BEATS_PER_TURN` is trimmed as `shape`, before its
references are read), then the references, lights and pictures of a kept beat. A turn's
corrections are therefore ordered beat by beat.
"""

from collections.abc import Callable, Sequence

from narrative_rogue.arbiter.corrections import CorrectionKind
from narrative_rogue.arbiter.encounter import SPENT, Encounter
from narrative_rogue.arbiter.episode import Aftermath, Beat, Turn, TurnJudgement
from narrative_rogue.arbiter.held_things import unheld_thing
from narrative_rogue.arbiter.near_ids import (
    challenge_in_picture_form,
    liability_holder,
    misplaced_piece,
)
from narrative_rogue.arbiter.piece_credit import Named, credit_pieces
from narrative_rogue.arbiter.repair_log import (
    MAX_BEATS_PER_TURN,
    MAX_PICTURES_PER_BEAT,
    TURNS,
    EpisodeRejected,
    RepairLog,
    first_of_each,
    indexed,
    kept,
    values,
    within,
)

__all__ = ["TurnRepair", "cost_takers", "enforce_aftermath", "enforce_turn"]


def cost_takers(turn: TurnJudgement) -> frozenset[str]:
    """The members a cost of theirs other than Spent fired for in this turn, as checked: a cost
    can take what another forward member holds (Strong Back takes loads out of other people's
    hands), Spent only drops things."""
    return frozenset(liability.member for liability in turn.fired if liability.source != SPENT)


class TurnRepair:
    """One narrated turn's beats, made legal one at a time in the order sent. `turn_index`
    counts from 0, as in the episode's `turns`; `cost_takers` come from the same turn's checked
    judgement; every correction goes to `log`."""

    def __init__(
        self,
        turn_index: int,
        *,
        encounter: Encounter,
        cost_takers: frozenset[str],
        log: RepairLog,
    ) -> None:
        self._index = turn_index
        self._encounter = encounter
        self._cost_takers = cost_takers
        self._log = log
        self._kept: list[Beat] = []

    def add(self, position: int, beat: Beat) -> Beat | None:
        """The beat sent at `position` in the turn's `beats`, as it may be shown, or None when it
        is dropped or trimmed."""
        encounter, log = self._encounter, self._log
        path = f"turns[{self._index}].beats[{position}]"
        beat = _with_challenge_id(beat, "actor", path, encounter, log)
        problem = _beat_problem(beat, encounter)
        if problem is not None:
            log.add(_beat_drop_kind(beat, encounter), path, f"dropped: {problem}")
            return None
        if len(self._kept) >= MAX_BEATS_PER_TURN:
            log.add("shape", path, f"trimmed: at most {MAX_BEATS_PER_TURN} beats per turn")
            return None
        shown = _beat(beat, path, self._index + 1, encounter, self._cost_takers, log)
        self._kept.append(shown)
        return shown

    def close(self) -> tuple[Beat, ...]:
        """The turn's kept beats, in order; `EpisodeRejected` when none is left to show."""
        if not self._kept:
            raise EpisodeRejected(f"turn {self._index + 1} has no beats left to show")
        return tuple(self._kept)


def enforce_turn(
    turn: Turn, index: int, encounter: Encounter, cost_takers: frozenset[str], log: RepairLog
) -> Turn:
    """The narrated turn at `index` with every beat repaired by one `TurnRepair`."""
    repair = TurnRepair(index, encounter=encounter, cost_takers=cost_takers, log=log)
    for position, beat in enumerate(turn.beats):
        repair.add(position, beat)
    return turn.model_copy(update={"beats": repair.close()})


def _beat_problem(beat: Beat, encounter: Encounter) -> str | None:
    """Why the beat cannot be shown, or None: an actor who is not one here, or an action that calls
    the actor's own a thing the scene holds none of (`arbiter.held_things`)."""
    if beat.actor not in encounter.actor_ids:
        if _real_piece(beat.actor, encounter):
            return f"{beat.actor!r} is a committed piece, not an actor; it acts through `crew`"
        return f"{beat.actor!r} is not an actor here"
    thing = unheld_thing(beat.action, beat.actor, encounter)
    if thing is not None:
        return f"{beat.action!r} names {thing!r}, which nothing in the scene is"
    return None


def _beat_drop_kind(beat: Beat, encounter: Encounter) -> CorrectionKind:
    """A beat acted by a committed piece is a real id in the wrong field; any other drop invents."""
    if beat.actor not in encounter.actor_ids and _real_piece(beat.actor, encounter):
        return "misplaced_id"
    return "invented_reference"


def _real_piece(named: str, encounter: Encounter) -> bool:
    """Whether `named` is a committed piece, as its own id or in the wrong form
    (`arbiter.near_ids.misplaced_piece`)."""
    return named in encounter.committed_piece_ids or misplaced_piece(named, encounter) is not None


def _beat(
    beat: Beat,
    path: str,
    turn: int,
    encounter: Encounter,
    cost_takers: frozenset[str],
    log: RepairLog,
) -> Beat:
    beat = _beat_references(beat, path, encounter, cost_takers, log)
    return beat.model_copy(
        update={"pictures": _beat_pictures(beat, path, turn, encounter, log)}
    )


def _with_challenge_id(
    beat: Beat, field: str, path: str, encounter: Encounter, log: RepairLog
) -> Beat:
    """The beat with its actor or target (`field`) given as the challenge's id where it names the
    challenge in its picture's form."""
    value = getattr(beat, field)
    if value is None or not challenge_in_picture_form(value, encounter):
        return beat
    challenge = encounter.challenge.id
    log.add(
        "misplaced_id",
        f"{path}.{field}",
        f"replaced by {challenge!r}: {value!r} is the challenge's picture, not its id",
    )
    return beat.model_copy(update={field: challenge})


def _with_liability_holder(beat: Beat, path: str, encounter: Encounter, log: RepairLog) -> Beat:
    """The beat with a target naming a forward member's own trait, scar or held wound, whole or
    shortened, given that member, when exactly one holds it (`arbiter.near_ids`)."""
    target = beat.target
    if target is None or target in encounter.actor_ids | encounter.committed_piece_ids:
        return beat
    member = liability_holder(target, encounter)
    if member is None:
        return beat
    log.add(
        "misplaced_id",
        f"{path}.target",
        f"replaced by {member!r}: {target!r} is their own, not a piece or an actor",
    )
    return beat.model_copy(update={"target": member})


def _items_usable(beat: Beat, encounter: Encounter, cost_takers: frozenset[str]) -> frozenset[str]:
    """The items a beat's actor may use: their own, and any a forward member carries when a cost
    of theirs fired this turn (`cost_takers`)."""
    if beat.actor in cost_takers:
        return encounter.carried_item_ids
    return encounter.items_usable_by(beat.actor)


def _beat_references(
    beat: Beat, path: str, encounter: Encounter, cost_takers: frozenset[str], log: RepairLog
) -> Beat:
    """The beat with a target naming the challenge's picture given the challenge's id and one
    naming a forward member's own liability given that member, every other id it names that is
    not the encounter's cleared or dropped, and its lights credited and lit once each
    (`arbiter.piece_credit`)."""
    beat = _with_challenge_id(beat, "target", path, encounter, log)
    beat = _with_liability_holder(beat, path, encounter, log)
    update: dict[str, object] = {}
    carried = encounter.carried_item_ids
    # Each field: what it may hold, why another value is cleared, and the real ids that are only
    # misplaced there (an item in the wrong hands or in the wrong form), cleared but no invention.
    references: Sequence[tuple[str, frozenset[str], str, Callable[[str], bool]]] = (
        (
            "item",
            _items_usable(beat, encounter, cost_takers),
            f"not usable by {beat.actor!r}",
            lambda value: value in carried or misplaced_piece(value, encounter) in carried,
        ),
        (
            "target",
            encounter.actor_ids | encounter.committed_piece_ids,
            "no actor or committed piece",
            lambda value: misplaced_piece(value, encounter) is not None,
        ),
        (
            "close_up",
            carried,
            "not a carried item",
            lambda value: misplaced_piece(value, encounter) in carried,
        ),
    )
    for field, allowed, reason, misplaced in references:
        value = getattr(beat, field)
        if value is not None and value not in allowed:
            if misplaced(value):
                log.add(
                    "misplaced_id",
                    f"{path}.{field}",
                    f"cleared: {value!r} is {reason}, a real id in the wrong place",
                )
            else:
                log.add(
                    "invented_reference", f"{path}.{field}", f"cleared: {value!r} is {reason}"
                )
            update[field] = None
    named = [Named(piece) for piece in beat.lights]
    credited = log.credited(credit_pieces(named, f"{path}.lights", "lit", encounter))
    update["lights"] = tuple(piece for piece in credited if piece is not None)
    return beat.model_copy(update=update)


def _beat_pictures(
    beat: Beat, path: str, turn: int, encounter: Encounter, log: RepairLog
) -> tuple[str, ...]:
    """The page's pictures: at most two, each allowed in this turn, never none."""
    fallback = encounter.portrait_of(beat.actor) or encounter.main_plate
    pictures = within(
        indexed(beat.pictures),
        MAX_PICTURES_PER_BEAT,
        f"{path}.pictures",
        "pictures per page",
        log,
    )
    if not pictures:
        log.add("shape", f"{path}.pictures", f"no picture; {fallback!r} is shown")
        return (fallback,)
    allowed = {picture for _, picture in pictures if encounter.picture_allowed(picture, turn)}
    shown: list[str] = []
    for position, picture in pictures:
        if picture in allowed:
            shown.append(picture)
            continue
        where = f"{path}.pictures[{position}]"
        problem = f"{picture!r} is not on the menu for turn {turn}"
        if fallback in allowed or fallback in shown:
            log.add("bad_picture", where, f"dropped: {problem}, and {fallback!r} is shown already")
        else:
            log.add("bad_picture", where, f"replaced by {fallback!r}: {problem}")
            shown.append(fallback)
    return tuple(shown)


# --- the aftermath --------------------------------------------------------------------------------


def enforce_aftermath(aftermath: Aftermath, encounter: Encounter, log: RepairLog) -> Aftermath:
    """The aftermath with its picture on the menu and one debrief line per forward member."""
    picture = aftermath.picture
    # The aftermath follows the last turn, so it may show what that turn may.
    if not encounter.picture_allowed(picture, TURNS):
        log.add(
            "bad_picture",
            "aftermath.picture",
            f"replaced by the main plate: {picture!r} is not on the menu",
        )
        picture = encounter.main_plate
    debrief = kept(
        indexed(aftermath.debrief),
        "aftermath.debrief",
        "invented_reference",
        lambda line: None
        if line.member in encounter.forward_ids
        else f"{line.member!r} did not step forward",
        log,
    )
    once = first_of_each(
        debrief, lambda line: line.member, "aftermath.debrief", "spoke already", log
    )
    return aftermath.model_copy(update={"picture": picture, "debrief": values(once)})
