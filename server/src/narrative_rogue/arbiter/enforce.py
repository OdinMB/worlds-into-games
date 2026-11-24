"""Makes a parsed episode legal for its encounter and records every change (ADR-0001, ADR-0002).

The bound schema is static, so the server checks every id and count against the encounter. Each
change is one `Correction`, whose `where` is a path into the episode as the model sent it:

- `invented_reference`: a beat whose actor is no forward member, the challenge, `crew` or
  committed piece is dropped, and so is a beat whose action calls its actor's own a thing nothing
  in the scene is ("his knife", `arbiter.held_things`); an item that is no carried one, a target
  that is neither an actor nor a committed piece, a close-up or an item spent on the ask that is
  not a carried item, an assessed, acted or lit id that stands for no committed piece and a
  debrief line for someone not forward are cleared or dropped. A fired cost's crossing of the
  forbids is the arbiter's own claim, which the grave rule reads; what a cost needs to cross, and
  when a line can be crossed, are the arbiter's to judge, and the bake-off's to measure, never the
  server's (ADR-0013).
- `misplaced_id`, which gate 5 does not count: a real id in the wrong form or field. The
  challenge's id in its picture's form (`challenge.<id>`, `challenge.<id>.main`) as a beat's
  actor or target is replaced by the id itself; a forward member's own trait, scar or held wound,
  whole or shortened, as a beat's target is replaced by that member, when exactly one holds it;
  the challenge or `crew` assessed, acted or lit as a piece is dropped, being an actor
  (`arbiter.piece_credit`); a fired cost's source that shortens one of its own member's traits,
  scars or held wounds, and no other forward member's, is replaced by the real one, and so is a
  pick that shortens exactly one entry on the list (`arbiter.near_ids`). Dropped or cleared as an
  invention would be, but counted apart (ADR-0015): a committed piece in the wrong form (its
  picture's id, or a member's id joined to an item they carry) assessed, acted, lit or as a beat's
  target or close-up; a committed piece (the rite, a custom, an item) acting a beat, which it
  does only through `crew`; and a carried item as a beat's item in hands that cannot use it (a
  member uses what they carry, and, on a turn a cost of theirs other than Spent fired, what
  another forward member carries, which the cost may take from their hands; `crew` what any
  forward member carries, the challenge nothing). An item spent on the ask and a fired cost, which
  the outcome reads, stay inventions when they name nothing real.
- `liability_as_piece`, which gate 5 does not count: a forward member's own trait, scar or held
  wound card, or one of them shortened, assessed, acted or lit as a piece is credited to that
  member, or dropped when several forward members hold it; so is `spent`, credited to the one
  member who arrived Spent or dropped when none or several did. A credited entry for a piece
  that keeps another entry is merged into that one as `liability_merged`, which the bake-off
  counts apart from every repair (`arbiter.piece_credit`).
- `invented_liability`: a fired cost whose member is not forward or lacks the source, after the
  source repair above. (A `spent` listed after a kept `rest` on its member is dropped by
  `arbiter.consequences`, which knows which picks stand, as `stale_spent`.)
- `invalid_consequence`: a turn's pick, cleared with its target, whose entry is not on the
  encounter's list, or whose target, for an entry on a member or an item, is not one
  `Encounter.targets_for` allows (a missing target included).
- `bad_picture`: a picture off the menu or outside its turns falls back to the actor's portrait
  for a member, else to the main plate (the challenge, `crew`, the aftermath); a fallback
  already on the page is not shown twice.
- `shape`: beats beyond 5 a turn (counted after dropping), pictures beyond 2 a page, deciding
  lines beyond 3, a member's second debrief line, an item spent on the ask a second time and a
  piece named directly a second time (an assessment keeps its first decisive entry, a page its
  first light, a turn its first acting) are trimmed; a target on an entry that falls on the
  caravan, or beside no pick, is cleared and the pick kept; a page without a picture gets the
  fallback.

Items spent on the ask keep the order sent. They leave the loadout but are never a bad
consequence: `targets_for` leaves them out of what an `item-lost` may fall on
(`arbiter.inventory`).

Each entry the model sent gets one correction at most for what it names as a piece.

Each invention (`invented_reference`, `invented_liability`) carries whether its drop changed what
the encounter gave or took, judged by putting the dropped fired cost or spent item back and asking
the consequence rules again (`arbiter.dropped_effect`, ADR-0014); a drop the outcome never reads
changed nothing.

The picks are clamped last, by `arbiter.consequences`, whose corrections follow enforce's. Two
shapes cannot be repaired and raise `EpisodeRejected`: other than 3 turns, judged or narrated,
and a turn left without beats.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from narrative_rogue.arbiter.consequences import clamp_consequences
from narrative_rogue.arbiter.corrections import Correction, CorrectionKind
from narrative_rogue.arbiter.dropped_effect import (
    PutBack,
    fired_put_back,
    spent_put_back,
    with_effects,
)
from narrative_rogue.arbiter.encounter import ALL_TURNS, SPENT, Encounter
from narrative_rogue.arbiter.episode import (
    Aftermath,
    Beat,
    Episode,
    FiredLiability,
    Judgement,
    PieceEffect,
    PieceJudgement,
    Turn,
    TurnJudgement,
)
from narrative_rogue.arbiter.held_things import unheld_thing
from narrative_rogue.arbiter.near_ids import (
    challenge_in_picture_form,
    liability_holder,
    misplaced_piece,
    shortened_entry,
    shortened_liability,
)
from narrative_rogue.arbiter.piece_credit import Credit, Named, credit_pieces
from narrative_rogue.content.models import ConsequenceEntry

__all__ = ["Correction", "EnforcedEpisode", "EpisodeRejected", "enforce"]

TURNS = len(ALL_TURNS)
MAX_BEATS_PER_TURN = 5
MAX_PICTURES_PER_BEAT = 2
MAX_DECIDING_LINES = 3


class EpisodeRejected(Exception):
    """An episode no repair can make legal, so none of it can be shown."""


@dataclass(frozen=True)
class EnforcedEpisode:
    """The episode as the game may show it, and every change made to get there: enforce's own in
    the order made, then the consequence rules'."""

    episode: Episode
    corrections: tuple[Correction, ...]


def enforce(episode: Episode, encounter: Encounter) -> EnforcedEpisode:
    """The episode repaired for `encounter` and clamped by the consequence rules, or
    `EpisodeRejected`. Each invention dropped carries whether its drop changed the outcome
    (`arbiter.dropped_effect`)."""
    _require_every_turn(episode)
    log = _Log()
    judgement = _judgement(episode.judgement, encounter, log)
    repaired = Episode(
        judgement=judgement,
        turns=tuple(
            _turn(turn, index, encounter, _cost_takers(judgement.turns[index]), log)
            for index, turn in enumerate(episode.turns)
        ),
        aftermath=_aftermath(episode.aftermath, encounter, log),
    )
    clamped, clamps = clamp_consequences(repaired if log.corrections else episode, encounter)
    corrections = with_effects(log.corrections, log.put_backs, repaired, encounter)
    return EnforcedEpisode(clamped, (*corrections, *clamps))


class _Log:
    """The corrections in the order made, and, for each detail dropped that the outcome reads,
    what puts it back (by the correction's position), so its effect can be judged."""

    def __init__(self) -> None:
        self.corrections: list[Correction] = []
        self.put_backs: dict[int, PutBack] = {}

    def add(
        self, kind: CorrectionKind, where: str, detail: str, put_back: PutBack | None = None
    ) -> None:
        if put_back is not None:
            self.put_backs[len(self.corrections)] = put_back
        self.corrections.append(Correction(kind, where, detail))

    def credited(self, credits: Sequence[Credit]) -> list[str | None]:
        """Each entry's piece as credited (None: dropped), recording every change made to get
        there."""
        self.corrections.extend(c.correction for c in credits if c.correction is not None)
        return [credit.piece for credit in credits]


# Lists are repaired as (position in the episode as sent, entry) pairs, so every path names the
# entry the model wrote, whatever was dropped before it.
type _Indexed[T] = list[tuple[int, T]]


def _indexed[T](entries: Sequence[T]) -> _Indexed[T]:
    return list(enumerate(entries))


def _values[T](entries: _Indexed[T]) -> tuple[T, ...]:
    return tuple(entry for _, entry in entries)


def _kept[T](
    entries: _Indexed[T],
    path: str,
    kind: CorrectionKind | Callable[[T], CorrectionKind],
    problem: Callable[[T], str | None],
    log: _Log,
    put_back: Callable[[T], PutBack] | None = None,
) -> _Indexed[T]:
    """The entries `problem` finds nothing wrong with; each other one is dropped and recorded as
    `kind` (or the kind it gives that entry), with what puts it back when the outcome reads it
    (`put_back`)."""
    kept: _Indexed[T] = []
    for position, entry in entries:
        reason = problem(entry)
        if reason is None:
            kept.append((position, entry))
        else:
            restore = put_back(entry) if put_back is not None else None
            dropped_as = kind(entry) if callable(kind) else kind
            log.add(dropped_as, f"{path}[{position}]", f"dropped: {reason}", restore)
    return kept


def _within[T](entries: _Indexed[T], limit: int, path: str, what: str, log: _Log) -> _Indexed[T]:
    """The first `limit` entries (shape); each one beyond is trimmed and recorded."""
    for position, _ in entries[limit:]:
        log.add("shape", f"{path}[{position}]", f"trimmed: at most {limit} {what}")
    return entries[:limit]


def _first_of_each[T](
    entries: _Indexed[T], key: Callable[[T], str], path: str, again: str, log: _Log
) -> _Indexed[T]:
    """Each key's first entry (shape); a later one is trimmed and recorded as `again`."""
    seen: set[str] = set()
    first: _Indexed[T] = []
    for position, entry in entries:
        named = key(entry)
        if named in seen:
            log.add("shape", f"{path}[{position}]", f"trimmed: {named!r} {again}")
            continue
        seen.add(named)
        first.append((position, entry))
    return first


# --- what cannot be repaired ----------------------------------------------------------------------


def _require_every_turn(episode: Episode) -> None:
    judged, narrated = len(episode.judgement.turns), len(episode.turns)
    if judged != TURNS or narrated != TURNS:
        raise EpisodeRejected(
            f"an episode needs exactly {TURNS} turns, judged and narrated; this one has {judged} "
            f"judged and {narrated} narrated"
        )


# --- the judgement --------------------------------------------------------------------------------


def _judgement(judgement: Judgement, encounter: Encounter, log: _Log) -> Judgement:
    pieces = _assessments(judgement.pieces, encounter, log)
    spent = _spent_on_ask(judgement.spent_on_ask, encounter, log)
    turns = tuple(
        _turn_judgement(turn, index, encounter, frozenset(spent), log)
        for index, turn in enumerate(judgement.turns)
    )
    deciding = _within(
        _indexed(judgement.deciding),
        MAX_DECIDING_LINES,
        "judgement.deciding",
        "deciding lines",
        log,
    )
    return judgement.model_copy(
        update={
            "pieces": pieces,
            "spent_on_ask": spent,
            "turns": turns,
            "deciding": _values(deciding),
        }
    )


def _assessments(
    pieces: Sequence[PieceJudgement], encounter: Encounter, log: _Log
) -> tuple[PieceJudgement, ...]:
    """The assessments as credited: one per committed piece, its first decisive one kept."""
    named = [Named(p.piece, preferred=p.effect == PieceEffect.decisive) for p in pieces]
    credited = log.credited(credit_pieces(named, "judgement.pieces", "assessed", encounter))
    return tuple(
        assessment.model_copy(update={"piece": piece})
        for assessment, piece in zip(pieces, credited, strict=True)
        if piece is not None
    )


def _spent_on_ask(spent: Sequence[str], encounter: Encounter, log: _Log) -> tuple[str, ...]:
    """The carried items spent on the ask, each once, in the order sent."""
    path = "judgement.spent_on_ask"
    carried = _kept(
        _indexed(spent),
        path,
        "invented_reference",
        lambda item: None
        if item in encounter.carried_item_ids
        else f"{item!r} is not a carried item",
        log,
        put_back=spent_put_back,
    )
    return _values(_first_of_each(carried, lambda item: item, path, "is spent already", log))


def _turn_judgement(
    turn: TurnJudgement,
    index: int,
    encounter: Encounter,
    spent_on_ask: frozenset[str],
    log: _Log,
) -> TurnJudgement:
    """The turn with its acted pieces credited, its fired costs repaired and checked and its pick
    checked."""
    path = f"judgement.turns[{index}]"
    named = [Named(piece) for piece in turn.acted]
    acted = log.credited(credit_pieces(named, f"{path}.acted", "acted", encounter))
    fired = _kept(
        _with_real_sources(turn.fired, f"{path}.fired", encounter, log),
        f"{path}.fired",
        "invented_liability",
        lambda liability: _liability_problem(liability, encounter),
        log,
        put_back=lambda liability: fired_put_back(index, liability),
    )
    consequence, target = _pick(turn, path, encounter, spent_on_ask, log)
    return turn.model_copy(
        update={
            "acted": tuple(piece for piece in acted if piece is not None),
            "fired": _values(fired),
            "consequence": consequence,
            "target": target,
        }
    )


def _with_real_sources(
    fired: Sequence[FiredLiability], path: str, encounter: Encounter, log: _Log
) -> _Indexed[FiredLiability]:
    """The fired costs in order, a source that shortens a real one of its own member's replaced by
    that one."""
    repaired: _Indexed[FiredLiability] = []
    for position, liability in _indexed(fired):
        real = _real_source(liability, encounter)
        if real is not None:
            log.add(
                "misplaced_id",
                f"{path}[{position}].source",
                f"replaced by {real!r}: {liability.source!r} shortens it",
            )
            liability = liability.model_copy(update={"source": real})
        repaired.append((position, liability))
    return repaired


def _real_source(liability: FiredLiability, encounter: Encounter) -> str | None:
    """The member's own trait, scar or held wound a fired cost's unknown source shortens, when it
    shortens that one and no other forward member's; None otherwise, and for a real id."""
    source = liability.source
    if source == SPENT or encounter.holders_of(source):
        return None
    match = shortened_liability(source, encounter)
    if match is None or match[0] != liability.member:
        return None
    return match[1]


def _liability_problem(liability: FiredLiability, encounter: Encounter) -> str | None:
    """Why the member could not have fired this cost, or None if they could."""
    if liability.member not in encounter.forward_ids:
        return f"{liability.member!r} did not step forward"
    if liability.source not in encounter.liability_sources(liability.member):
        return f"{liability.member!r} has no {liability.source!r} to fire"
    return None


def _pick(
    turn: TurnJudgement, path: str, encounter: Encounter, spent_on_ask: frozenset[str], log: _Log
) -> tuple[str | None, str | None]:
    """The turn's consequence and target as checked: an entry off the encounter's list, or a
    member or item entry without a target it may fall on, is cleared with its target; a target
    where none belongs (beside no pick, or on a caravan entry) is cleared alone."""
    if turn.consequence is None:
        if turn.target is not None:
            log.add("shape", f"{path}.target", f"cleared: {turn.target!r} has no pick to be")
        return None, None
    entry = encounter.consequence(turn.consequence) or _shortened_entry(
        turn.consequence, f"{path}.consequence", encounter, log
    )
    if entry is None:
        problem = f"{turn.consequence!r} is not on this encounter's consequence list"
        log.add("invalid_consequence", f"{path}.consequence", f"cleared with its target: {problem}")
        return None, None
    if entry.falls_on == "caravan":
        if turn.target is not None:
            log.add(
                "shape",
                f"{path}.target",
                f"cleared: {entry.id!r} falls on the caravan, so it takes no target",
            )
        return entry.id, None
    problem = _target_problem(entry, turn.target, encounter, spent_on_ask)
    if problem is not None:
        log.add("invalid_consequence", f"{path}.consequence", f"cleared with its target: {problem}")
        return None, None
    return entry.id, turn.target


def _shortened_entry(
    named: str, path: str, encounter: Encounter, log: _Log
) -> ConsequenceEntry | None:
    """The one entry on the list `named` shortens (`arbiter.near_ids`), recorded as a misplaced
    real id; None when it shortens none or several."""
    entry = shortened_entry(named, encounter)
    if entry is not None:
        log.add("misplaced_id", path, f"replaced by {entry.id!r}: {named!r} shortens it")
    return entry


def _target_problem(
    entry: ConsequenceEntry, target: str | None, encounter: Encounter, spent_on_ask: frozenset[str]
) -> str | None:
    """Why a member or item entry cannot fall on this target, or None if it can: the target must
    be one `Encounter.targets_for` allows. An item spent on the ask is not among them, so a bad
    consequence never takes it."""
    if target is None:
        return f"{entry.id!r} falls on a {entry.falls_on}, but names none"
    if target not in encounter.targets_for(entry, spent_on_ask):
        return f"{entry.id!r} cannot fall on {target!r}"
    return None


# --- the story ------------------------------------------------------------------------------------


def _cost_takers(turn: TurnJudgement) -> frozenset[str]:
    """The members a cost of theirs other than Spent fired for in this turn, as checked: a cost
    can take what another forward member holds (Strong Back takes loads out of other people's
    hands), Spent only drops things."""
    return frozenset(liability.member for liability in turn.fired if liability.source != SPENT)


def _turn(
    turn: Turn, index: int, encounter: Encounter, cost_takers: frozenset[str], log: _Log
) -> Turn:
    path = f"turns[{index}]"
    sent = [
        (position, _with_challenge_id(beat, "actor", f"{path}.beats[{position}]", encounter, log))
        for position, beat in _indexed(turn.beats)
    ]
    beats = _kept(
        sent,
        f"{path}.beats",
        lambda beat: _beat_drop_kind(beat, encounter),
        lambda beat: _beat_problem(beat, encounter),
        log,
    )
    beats = _within(beats, MAX_BEATS_PER_TURN, f"{path}.beats", "beats per turn", log)
    if not beats:
        raise EpisodeRejected(f"turn {index + 1} has no beats left to show")
    number = index + 1
    return turn.model_copy(
        update={
            "beats": tuple(
                _beat(beat, f"{path}.beats[{position}]", number, encounter, cost_takers, log)
                for position, beat in beats
            )
        }
    )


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
    log: _Log,
) -> Beat:
    beat = _beat_references(beat, path, encounter, cost_takers, log)
    return beat.model_copy(
        update={"pictures": _beat_pictures(beat, path, turn, encounter, log)}
    )


def _with_challenge_id(
    beat: Beat, field: str, path: str, encounter: Encounter, log: _Log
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


def _with_liability_holder(beat: Beat, path: str, encounter: Encounter, log: _Log) -> Beat:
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
    of theirs fired this turn (`_cost_takers`)."""
    if beat.actor in cost_takers:
        return encounter.carried_item_ids
    return encounter.items_usable_by(beat.actor)


def _beat_references(
    beat: Beat, path: str, encounter: Encounter, cost_takers: frozenset[str], log: _Log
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
    beat: Beat, path: str, turn: int, encounter: Encounter, log: _Log
) -> tuple[str, ...]:
    """The page's pictures: at most two, each allowed in this turn, never none."""
    fallback = encounter.portrait_of(beat.actor) or encounter.main_plate
    pictures = _within(
        _indexed(beat.pictures),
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


def _aftermath(aftermath: Aftermath, encounter: Encounter, log: _Log) -> Aftermath:
    picture = aftermath.picture
    # The aftermath follows the last turn, so it may show what that turn may.
    if not encounter.picture_allowed(picture, TURNS):
        log.add(
            "bad_picture",
            "aftermath.picture",
            f"replaced by the main plate: {picture!r} is not on the menu",
        )
        picture = encounter.main_plate
    debrief = _kept(
        _indexed(aftermath.debrief),
        "aftermath.debrief",
        "invented_reference",
        lambda line: None
        if line.member in encounter.forward_ids
        else f"{line.member!r} did not step forward",
        log,
    )
    once = _first_of_each(
        debrief, lambda line: line.member, "aftermath.debrief", "spoke already", log
    )
    return aftermath.model_copy(update={"picture": picture, "debrief": _values(once)})
