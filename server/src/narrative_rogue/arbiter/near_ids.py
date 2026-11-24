"""Says which real encounter id an id the model got nearly right stands for: the challenge named in
its picture's form, or a forward member's trait, scar or held wound shortened.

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
"""

from narrative_rogue.arbiter.encounter import Encounter

__all__ = ["challenge_in_picture_form", "shortened_liability"]


def challenge_in_picture_form(named: str, encounter: Encounter) -> bool:
    """Whether `named` is the challenge's id written as its picture is: `challenge.<id>`, or its
    main plate, `challenge.<id>.main`."""
    challenge = f"challenge.{encounter.challenge.id}"
    return named in (challenge, f"{challenge}.main")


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


def _shortens(named: str, liability: str, member_id: str) -> bool:
    """Whether `named` is `liability` without its member's id in front, or cut short at a hyphen
    after two words or more. A single word is a scene word ("sand", "sun", "salt"), never read as
    a wound or scar whose id happens to begin with it."""
    without_member = liability.removeprefix(f"{member_id}-")
    cut_short = "-" in named and liability.startswith(f"{named}-")
    return (without_member != liability and named == without_member) or cut_short
