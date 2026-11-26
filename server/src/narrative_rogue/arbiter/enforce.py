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

This module holds the judgement's checks and `enforce`'s composition. The told story's repairs
(beats, their references and pictures, the aftermath) are in `arbiter.enforce_story`, which
repairs a turn beat by beat so the streamed episode (`arbiter.live_episode`) runs the same units;
the shared log, list helpers, limits and `EpisodeRejected` are in `arbiter.repair_log`.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from narrative_rogue.arbiter.consequences import clamp_consequences
from narrative_rogue.arbiter.corrections import Correction
from narrative_rogue.arbiter.dropped_effect import fired_put_back, spent_put_back, with_effects
from narrative_rogue.arbiter.encounter import SPENT, Encounter
from narrative_rogue.arbiter.enforce_story import cost_takers, enforce_aftermath, enforce_turn
from narrative_rogue.arbiter.episode import (
    Episode,
    FiredLiability,
    Judgement,
    PieceEffect,
    PieceJudgement,
    TurnJudgement,
)
from narrative_rogue.arbiter.near_ids import shortened_entry, shortened_liability
from narrative_rogue.arbiter.piece_credit import Named, credit_pieces
from narrative_rogue.arbiter.repair_log import (
    TURNS,
    EpisodeRejected,
    Indexed,
    RepairLog,
    first_of_each,
    indexed,
    kept,
    values,
    within,
)
from narrative_rogue.content.models import ConsequenceEntry

__all__ = ["Correction", "EnforcedEpisode", "EpisodeRejected", "enforce", "enforce_judgement"]

MAX_DECIDING_LINES = 3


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
    log = RepairLog()
    judgement = _judgement(episode.judgement, encounter, log)
    repaired = Episode(
        judgement=judgement,
        turns=tuple(
            enforce_turn(turn, index, encounter, cost_takers(judgement.turns[index]), log)
            for index, turn in enumerate(episode.turns)
        ),
        aftermath=enforce_aftermath(episode.aftermath, encounter, log),
    )
    clamped, clamps = clamp_consequences(repaired if log.corrections else episode, encounter)
    corrections = with_effects(log.corrections, log.put_backs, judgement, encounter)
    return EnforcedEpisode(clamped, (*corrections, *clamps))


def enforce_judgement(judgement: Judgement, encounter: Encounter) -> tuple[Judgement, bool]:
    """The judgement repaired as `enforce` repairs it within its episode, read before its story
    as while streaming (`arbiter.live_episode`); and whether an invention it dropped moved the
    outcome (`arbiter.dropped_effect`), which only the judgement decides. Whether such an episode
    is kept also needs the count of its every invention, which only the whole episode gives."""
    log = RepairLog()
    repaired = _judgement(judgement, encounter, log)
    judged = with_effects(log.corrections, log.put_backs, repaired, encounter)
    return repaired, any(correction.moved_outcome for correction in judged)


# --- what cannot be repaired ----------------------------------------------------------------------


def _require_every_turn(episode: Episode) -> None:
    judged, narrated = len(episode.judgement.turns), len(episode.turns)
    if judged != TURNS or narrated != TURNS:
        raise EpisodeRejected(
            f"an episode needs exactly {TURNS} turns, judged and narrated; this one has {judged} "
            f"judged and {narrated} narrated"
        )


# --- the judgement --------------------------------------------------------------------------------


def _judgement(judgement: Judgement, encounter: Encounter, log: RepairLog) -> Judgement:
    pieces = _assessments(judgement.pieces, encounter, log)
    spent = _spent_on_ask(judgement.spent_on_ask, encounter, log)
    turns = tuple(
        _turn_judgement(turn, index, encounter, frozenset(spent), log)
        for index, turn in enumerate(judgement.turns)
    )
    deciding = within(
        indexed(judgement.deciding),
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
            "deciding": values(deciding),
        }
    )


def _assessments(
    pieces: Sequence[PieceJudgement], encounter: Encounter, log: RepairLog
) -> tuple[PieceJudgement, ...]:
    """The assessments as credited: one per committed piece, its first decisive one kept."""
    named = [Named(p.piece, preferred=p.effect == PieceEffect.decisive) for p in pieces]
    credited = log.credited(credit_pieces(named, "judgement.pieces", "assessed", encounter))
    return tuple(
        assessment.model_copy(update={"piece": piece})
        for assessment, piece in zip(pieces, credited, strict=True)
        if piece is not None
    )


def _spent_on_ask(spent: Sequence[str], encounter: Encounter, log: RepairLog) -> tuple[str, ...]:
    """The carried items spent on the ask, each once, in the order sent."""
    path = "judgement.spent_on_ask"
    carried = kept(
        indexed(spent),
        path,
        "invented_reference",
        lambda item: None
        if item in encounter.carried_item_ids
        else f"{item!r} is not a carried item",
        log,
        put_back=spent_put_back,
    )
    return values(first_of_each(carried, lambda item: item, path, "is spent already", log))


def _turn_judgement(
    turn: TurnJudgement,
    index: int,
    encounter: Encounter,
    spent_on_ask: frozenset[str],
    log: RepairLog,
) -> TurnJudgement:
    """The turn with its acted pieces credited, its fired costs repaired and checked and its pick
    checked."""
    path = f"judgement.turns[{index}]"
    named = [Named(piece) for piece in turn.acted]
    acted = log.credited(credit_pieces(named, f"{path}.acted", "acted", encounter))
    fired = kept(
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
            "fired": values(fired),
            "consequence": consequence,
            "target": target,
        }
    )


def _with_real_sources(
    fired: Sequence[FiredLiability], path: str, encounter: Encounter, log: RepairLog
) -> Indexed[FiredLiability]:
    """The fired costs in order, a source that shortens a real one of its own member's replaced by
    that one."""
    repaired: Indexed[FiredLiability] = []
    for position, liability in indexed(fired):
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
    turn: TurnJudgement,
    path: str,
    encounter: Encounter,
    spent_on_ask: frozenset[str],
    log: RepairLog,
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
    named: str, path: str, encounter: Encounter, log: RepairLog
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
