"""Says which real encounter id an id the model got nearly right stands for: the challenge named in
its picture's form, a committed piece named in the wrong form, a forward member's trait, scar or
held wound shortened, or the one member whose liability, whole or shortened, was named where a
member belongs (a beat's target).

The bake-off's first paid run on per-turn consequences found most of gate 5's inventions were
real ids in the wrong form or field (`server/eval-results/2026-11-24_1345_luna-low/
grading-misses.md`). `arbiter.piece_credit` and `arbiter.enforce` repair those through this
module and record them apart from inventions; anything it cannot match exactly once stays an
invention, so gate 5 still counts the slips that name nothing.

A shortening is a forward member's liability id with that member's own id dropped from its front
(`ledger-mind` for `nour-ledger-mind`), or the liability id cut short at a hyphen, keeping two
words or more (`nour-ledger`). It stands for that liability only when exactly one forward
member's liability matches it; two matches, from two members or from one, are a guess the server
does not make.

A consequence pick shortens an entry on the encounter's list when its words, two or more, are the
entry id's words in order with some left out (`seven-ropes-goodwill` for
`seven-ropes-wells-goodwill`, a slip the 2026-11-24 15:33 luna-low run made, which cost a real
good). It stands for that entry only when exactly one entry matches.

A committed piece is named in the wrong form (`misplaced_piece`) when its picture's id stands for
its own (`rite.ask-leave-aloud`, `item.palm-rope`, a forward member's portrait `crew.daoud`), or
when a forward member's id is joined to an item that member carries (`daoud-iron-spade`), slips
the 2026-11-24 23:28 luna-low run made (`grading.md`, section 2; ADR-0015). Another member's id
before the item, or an item nobody forward carries, names no committed piece.
"""

from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.content.models import ConsequenceEntry

__all__ = [
    "challenge_in_picture_form",
    "liability_holder",
    "misplaced_piece",
    "shortened_entry",
    "shortened_liability",
]


def challenge_in_picture_form(named: str, encounter: Encounter) -> bool:
    """Whether `named` is the challenge's id written as its picture is: `challenge.<id>`, or its
    main plate, `challenge.<id>.main`."""
    challenge = f"challenge.{encounter.challenge.id}"
    return named in (challenge, f"{challenge}.main")


def misplaced_piece(named: str, encounter: Encounter) -> str | None:
    """The committed piece `named` names in the wrong form: by its picture's id, or as a forward
    member's id joined to an item that member carries. None for anything else, a piece's own id
    included: look a real id up before asking here."""
    pictured = {
        **{member.crew.picture.id: member.id for member in encounter.forward},
        **{item.picture.id: item.id for member in encounter.forward for item in member.items},
        **{custom.picture.id: custom.id for custom in encounter.customs},
        **({encounter.rite.picture.id: encounter.rite.id} if encounter.rite else {}),
    }
    if named in pictured:
        return pictured[named]
    for member in encounter.forward:
        item = named.removeprefix(f"{member.id}-")
        if item != named and item in member.item_ids:
            return item
    return None


def shortened_liability(named: str, encounter: Encounter) -> tuple[str, str] | None:
    """The forward member and their trait, scar or held wound id that `named` shortens, when it
    shortens exactly one; None for none or several. An id that is itself real is no shortening:
    look it up before asking here."""
    matches = [
        (member.id, liability)
        for member in encounter.forward
        for liability in (*member.trait_ids, *member.wound_ids)
        if _shortens(named, liability, member.id)
    ]
    return matches[0] if len(matches) == 1 else None


def liability_holder(named: str, encounter: Encounter) -> str | None:
    """The one forward member whose own trait, scar or held wound `named` is, or shortens; None
    when it names none, or several members hold it."""
    holders = encounter.holders_of(named)
    if holders:
        return holders[0] if len(holders) == 1 else None
    match = shortened_liability(named, encounter)
    return match[0] if match is not None else None


def shortened_entry(named: str, encounter: Encounter) -> ConsequenceEntry | None:
    """The entry on the encounter's list whose id `named` shortens, when it shortens exactly one;
    None for none or several, and for a single word. Look a real id up before asking here."""
    words = named.split("-")
    if len(words) < 2:
        return None
    matches = [
        entry for entry in encounter.consequences if _words_in_order(words, entry.id.split("-"))
    ]
    return matches[0] if len(matches) == 1 else None


def _words_in_order(words: list[str], within: list[str]) -> bool:
    """Whether `words` all appear in `within`, in the same order, others between them allowed."""
    remaining = iter(within)
    return all(word in remaining for word in words)


def _shortens(named: str, liability: str, member_id: str) -> bool:
    """Whether `named` is `liability` without its member's id in front, or cut short at a hyphen
    after two words or more. A single word is a scene word ("sand", "sun", "salt"), never read as
    a wound or scar whose id happens to begin with it."""
    without_member = liability.removeprefix(f"{member_id}-")
    cut_short = "-" in named and liability.startswith(f"{named}-")
    return (without_member != liability and named == without_member) or cut_short
