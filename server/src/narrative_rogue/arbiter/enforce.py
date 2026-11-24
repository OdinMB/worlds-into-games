"""Makes a parsed episode legal for its encounter and records every change (ADR-0001, ADR-0002).

The bound schema is static, so the server checks every id and count against the encounter. Each
change is one `Correction`, whose `where` is a path into the episode as the model sent it:

- `invented_reference`: a beat whose actor is not a forward member, the challenge or `crew` is
  dropped; an item the actor cannot use (a member uses what they carry, `crew` what any forward
  member carries, the challenge nothing), a target that is neither an actor nor a committed
  piece, a close-up or an item spent on the ask that is not a carried item, an assessed or lit
  id that stands for no committed piece and a debrief line for someone not forward are cleared
  or dropped.
- `liability_as_piece`, which gate 5 does not count: a forward member's own trait, scar or held
  wound card assessed or lit as a piece is credited to that member, or dropped when several
  forward members hold it; a credited entry for a piece that keeps another entry is merged into
  that one (`arbiter.piece_credit`).
- `invented_liability`: a fired liability whose member is not forward or lacks the source.
- `invalid_consequence`: a consequence whose kind or wound card is not the encounter's, whose
  member is not forward, or whose item that member does not carry or spent on the ask.
- `bad_picture`: a picture off the menu or outside its turns falls back to the actor's portrait
  for a member, else to the main plate (the challenge, `crew`, the aftermath); a fallback
  already on the page is not shown twice.
- `shape`: beats beyond 5 a turn (counted after dropping), pictures beyond 2 a page, deciding
  lines beyond 3, a member's second debrief line, an item spent on the ask a second time and a
  piece named directly a second time (an assessment keeps its first decisive entry, a page its
  first light) are trimmed; a page without a picture gets the fallback.

Items spent on the ask keep the order sent. They leave the loadout but are no harm, so `harm`
never counts them (`arbiter.inventory`).

Each entry the model sent gets one correction at most for what it names as a piece.

Harm is clamped last, by `arbiter.harm`, whose corrections follow enforce's. Two shapes cannot be
repaired and raise `EpisodeRejected`: other than 3 turns, judged or narrated, and a turn left
without beats.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from narrative_rogue.arbiter.corrections import Correction, CorrectionKind
from narrative_rogue.arbiter.encounter import ALL_TURNS, Encounter
from narrative_rogue.arbiter.episode import (
    Aftermath,
    Beat,
    Consequence,
    Episode,
    FiredLiability,
    Judgement,
    PieceEffect,
    PieceJudgement,
    Turn,
    TurnJudgement,
)
from narrative_rogue.arbiter.harm import clamp_harm
from narrative_rogue.arbiter.piece_credit import Credit, Named, credit_pieces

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
    the order made, then harm's."""

    episode: Episode
    corrections: tuple[Correction, ...]


def enforce(episode: Episode, encounter: Encounter) -> EnforcedEpisode:
    """The episode repaired for `encounter` and clamped by the harm rules, or `EpisodeRejected`."""
    _require_every_turn(episode)
    log = _Log()
    repaired = Episode(
        judgement=_judgement(episode.judgement, encounter, log),
        turns=tuple(_turn(turn, index, encounter, log) for index, turn in enumerate(episode.turns)),
        aftermath=_aftermath(episode.aftermath, encounter, log),
    )
    clamped, harm = clamp_harm(repaired if log.corrections else episode, encounter)
    return EnforcedEpisode(clamped, (*log.corrections, *harm))


class _Log:
    def __init__(self) -> None:
        self.corrections: list[Correction] = []

    def add(self, kind: CorrectionKind, where: str, detail: str) -> None:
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
    kind: CorrectionKind,
    problem: Callable[[T], str | None],
    log: _Log,
) -> _Indexed[T]:
    """The entries `problem` finds nothing wrong with; each other one is dropped and recorded."""
    kept: _Indexed[T] = []
    for position, entry in entries:
        reason = problem(entry)
        if reason is None:
            kept.append((position, entry))
        else:
            log.add(kind, f"{path}[{position}]", f"dropped: {reason}")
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
    liabilities = _kept(
        _indexed(judgement.fired_liabilities),
        "judgement.fired_liabilities",
        "invented_liability",
        lambda liability: _liability_problem(liability, encounter),
        log,
    )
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
            "fired_liabilities": _values(liabilities),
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
    )
    return _values(_first_of_each(carried, lambda item: item, path, "is spent already", log))


def _turn_judgement(
    turn: TurnJudgement, index: int, encounter: Encounter, spent: frozenset[str], log: _Log
) -> TurnJudgement:
    consequences = _kept(
        _indexed(turn.consequences),
        f"judgement.turns[{index}].consequences",
        "invalid_consequence",
        lambda consequence: _consequence_problem(consequence, encounter, spent),
        log,
    )
    return turn.model_copy(update={"consequences": _values(consequences)})


def _liability_problem(liability: FiredLiability, encounter: Encounter) -> str | None:
    """Why the member could not have fired this cost, or None if they could."""
    if liability.member not in encounter.forward_ids:
        return f"{liability.member!r} did not step forward"
    if liability.source not in encounter.liability_sources(liability.member):
        return f"{liability.member!r} has no {liability.source!r} to fire"
    return None


def _consequence_problem(
    consequence: Consequence, encounter: Encounter, spent: frozenset[str]
) -> str | None:
    """Why the encounter cannot hand out this harm, or None if it can. An item spent on the ask
    is no harm, so a consequence that loses it is refused."""
    kind = encounter.consequence_kind(consequence.kind)
    if kind is None:
        return f"{consequence.kind!r} is not a consequence kind of this encounter"
    if consequence.member not in encounter.forward_ids:
        return f"{consequence.member!r} did not step forward"
    named = consequence.card_or_item
    match kind.takes:
        case "wound-card":
            if named not in encounter.wound_card_ids:
                return f"{named!r} is not a wound card of this encounter"
        case "item":
            if named not in encounter.items_of(consequence.member):
                return f"{consequence.member!r} does not carry {named!r}"
            if named in spent:
                return f"{named!r} is spent on the ask, not lost"
    return None


# --- the story ------------------------------------------------------------------------------------


def _turn(turn: Turn, index: int, encounter: Encounter, log: _Log) -> Turn:
    path = f"turns[{index}]"
    beats = _kept(
        _indexed(turn.beats),
        f"{path}.beats",
        "invented_reference",
        lambda beat: None
        if beat.actor in encounter.actor_ids
        else f"{beat.actor!r} is not an actor here",
        log,
    )
    beats = _within(beats, MAX_BEATS_PER_TURN, f"{path}.beats", "beats per turn", log)
    if not beats:
        raise EpisodeRejected(f"turn {index + 1} has no beats left to show")
    number = index + 1
    return turn.model_copy(
        update={
            "beats": tuple(
                _beat(beat, f"{path}.beats[{position}]", number, encounter, log)
                for position, beat in beats
            )
        }
    )


def _beat(beat: Beat, path: str, turn: int, encounter: Encounter, log: _Log) -> Beat:
    beat = _beat_references(beat, path, encounter, log)
    return beat.model_copy(
        update={"pictures": _beat_pictures(beat, path, turn, encounter, log)}
    )


def _beat_references(beat: Beat, path: str, encounter: Encounter, log: _Log) -> Beat:
    """The beat with every id it names that is not the encounter's cleared or dropped, and its
    lights credited and lit once each (`arbiter.piece_credit`)."""
    update: dict[str, object] = {}
    references: Sequence[tuple[str, frozenset[str], str]] = (
        ("item", encounter.items_usable_by(beat.actor), f"not usable by {beat.actor!r}"),
        (
            "target",
            encounter.actor_ids | encounter.committed_piece_ids,
            "no actor or committed piece",
        ),
        ("close_up", encounter.carried_item_ids, "not a carried item"),
    )
    for field, allowed, reason in references:
        value = getattr(beat, field)
        if value is not None and value not in allowed:
            log.add("invented_reference", f"{path}.{field}", f"cleared: {value!r} is {reason}")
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
