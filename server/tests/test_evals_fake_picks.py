"""The fake arbiter's pick ledger and the server's consequence rules cannot disagree: after any
picks the server kept, the ledger holds legal exactly the picks the server would keep next. So a
rule retuned in `arbiter.consequences` reaches the fake too, and the fake can drift neither
stricter (a pick the server keeps that the fake never makes) nor looser (one it would drop)."""

from collections.abc import Sequence
from functools import cache

import pytest

from narrative_rogue.arbiter.consequences import clamp_consequences
from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.episode import TurnJudgement
from narrative_rogue.content.models import ConsequenceEntry
from narrative_rogue.evals.fake_picks import FakePick, PickLedger
from tests.arbiter_support import judged, liability, listed_dune, make_episode

RUNNING = "singing-dune-forbids-running"
ENCOUNTERS = {
    # Alone: no per-member cap, so the crew cap and a card taken twice decide.
    "lone": listed_dune("tariq"),
    # Three members to wound, so the crew cap binds on its own; two arrived Spent to rest; three
    # items to lose; and a grave `lost`.
    "trio": listed_dune("idris", "tariq", "nadira"),
    # A held wound to be Lost by, and a grave wound outside the caps whose card a bad one lays.
    "with-hasna-running": listed_dune("hasna", "idris", forbids=RUNNING),
}

# A pick as (entry id, target), and a history of picks the server kept, each with its turn.
Pick = tuple[str, str | None]
Kept = tuple[tuple[ConsequenceEntry, str | None, TurnJudgement], ...]

_BLANK = make_episode()


@cache
def ending_with(entry_id: str, target: str | None, crossing: str | None) -> TurnJudgement:
    """A turn ending with this pick, firing `crossing` for its target across the forbids."""
    fired = [liability(target, crossing)] if target is not None and crossing is not None else []
    return TurnJudgement.model_validate(judged(entry_id, target, fired=fired))


def server_keeps(
    encounter: Encounter, kept: Kept, entry: ConsequenceEntry, target: str | None
) -> TurnJudgement | None:
    """A turn ending with this pick that the server keeps, unchanged, after the turns `kept`, or
    None if there is none: a grave pick is tried with each cost its target can fire, crossing
    the forbids."""
    crossings: Sequence[str | None] = (
        sorted(encounter.liability_sources(target))
        if entry.severity == "grave" and target is not None
        else (None,)
    )
    for crossing in crossings:
        turn = ending_with(entry.id, target, crossing)
        turns = (*(turn for _, _, turn in kept), turn)
        judgement = _BLANK.judgement.model_copy(update={"turns": turns})
        _, corrections = clamp_consequences(
            _BLANK.model_copy(update={"judgement": judgement}), encounter
        )
        if not corrections:
            return turn
    return None


def server_legal(encounter: Encounter, kept: Kept) -> dict[Pick, TurnJudgement]:
    """Every next pick, among the targets `Encounter.targets_for` allows, that the server keeps
    after `kept`, with the turn it keeps."""
    legal: dict[Pick, TurnJudgement] = {}
    for entry in encounter.consequences:
        allowed = encounter.targets_for(entry, frozenset())
        targets = (None,) if entry.falls_on == "caravan" else tuple(sorted(allowed))
        for target in targets:
            turn = server_keeps(encounter, kept, entry, target)
            if turn is not None:
                legal[(entry.id, target)] = turn
    return legal


def fake_legal(encounter: Encounter, kept: Kept) -> set[Pick]:
    """Every next pick the fake's ledger holds legal after keeping the same picks."""
    ledger = PickLedger(encounter)
    for entry, target, _ in kept:
        ledger.keep(FakePick(entry=entry, target=target))
    return {
        (entry.id, target) for entry in encounter.consequences for target in ledger.targets(entry)
    }


def history(kept: Kept) -> Sequence[Pick]:
    return [(entry.id, target) for entry, target, _ in kept]


@pytest.mark.parametrize("name", list(ENCOUNTERS))
def test_after_any_picks_the_server_kept_the_fake_holds_legal_exactly_what_it_would_keep(
    name: str,
) -> None:
    encounter = ENCOUNTERS[name]
    entries = {entry.id: entry for entry in encounter.consequences}
    # Turn 1's picks, then turn 2's after each kept turn 1, then turn 3's after each kept pair.
    frontier: list[Kept] = [()]
    compared: list[Kept] = []
    for _ in range(3):
        reached: list[Kept] = []
        for kept in frontier:
            server = server_legal(encounter, kept)
            fake = fake_legal(encounter, kept)
            assert fake == set(server), (
                history(kept),
                sorted(fake - set(server), key=str),
                sorted(set(server) - fake, key=str),
            )
            reached += [
                (*kept, (entries[entry_id], target, judged_turn))
                for (entry_id, target), judged_turn in server.items()
            ]
        compared, frontier = frontier, reached
    # The last round compared histories of two kept picks, so the rules had picks to read.
    assert compared and all(len(kept) == 2 for kept in compared)


def test_a_grave_that_needs_the_ask_met_on_its_turn_is_legal_only_once_the_fake_met_it() -> None:
    # The fake plans the ask met from its first good on, and writes that turn's ask as met; a
    # grave pick is no good, so its own turn's ask is met only when an earlier good met it.
    plain = listed_dune("idris", "tariq")
    forbids = plain.forbids
    taken = "singing-dune-whistler-taken"
    entries = tuple(
        entry.model_copy(update={"ask": "met-this-turn"}) if entry.id == taken else entry
        for entry in forbids.consequences
    )
    encounter = plain.model_copy(
        update={"forbids": forbids.model_copy(update={"consequences": entries})}
    )
    grave = next(entry for entry in encounter.consequences if entry.id == taken)
    good = next(entry for entry in encounter.consequences if entry.severity == "good")
    ledger = PickLedger(encounter)
    assert ledger.targets(grave) == ()
    ledger.keep(FakePick(entry=good, target=ledger.targets(good)[0]))
    assert ledger.targets(grave) == ("idris", "tariq")
