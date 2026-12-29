"""Says which thing a beat's action calls its actor's own when the scene holds no such thing: the
items-carried guardrail for what a beat says in words, beside the one `arbiter.enforce` keeps on
its `item` field.

Only what the forward members carry exists in the scene, with the place's own fixtures
(concept/decisions.md, "Only the loadout acts"). The 2026-11-24 23:28 luna-low run had Daoud lay
"his knife" against a stake or a door in three episodes with `item: null`, where nothing forward
was a knife, so the field check never saw it (`grading.md`, section 2; ADR-0015).

A thing is called the actor's own when "his", "her" or "their" comes before a word for something
a walker could carry, within a few words and before any word such as "of", "on" or "the" or any
mark such as a comma or a dash that starts another phrase ("his salt-cutter's knife", "their
knives", "his salt-knife"; not "his hand on the knife", "his feet, rope in hand" or "his
rope-burned palms": a hyphenated word names only its last part).
The words are the setting's `carried_things` (setting.yaml): what the crew have as items, and the
tools and blades they have none of. The thing is in the scene when the name of an item a forward
member carries, or one an entry on the encounter's list gives, holds the word; whose hands it is in
is the `item` field's check, not this one. A place's fixtures (a well's rope and bucket, a door, a
fire) are never called a walker's own, and the challenge's own things are its, so a beat the
challenge acts is not read.

It reads the action alone, the short verb phrase whose subject is the actor; the line is
narration or speech, where "his" can be anyone's. It never reads a fired cost or a pick, so a
beat it drops is story the outcome never reads (`arbiter.dropped_effect`).
"""

import re
from collections.abc import Iterator

from worlds_into_games.arbiter.encounter import CREW_ACTOR, Encounter
from worlds_into_games.content.models import Item

__all__ = ["unheld_thing"]

_POSSESSIVES = frozenset({"his", "her", "their"})
# A word that starts another phrase, after which the next word is no longer the actor's thing.
_PHRASE_BREAKS = frozenset(
    {
        "a", "an", "the", "of", "on", "in", "into", "to", "at", "by", "with", "from", "for",
        "over", "under", "against", "beside", "and", "or", "but", "as",
    }
)
# How many words after "his" may still name his thing: "his own short knife".
_WINDOW = 3
# A word (with its inner hyphens and apostrophes), or a mark that ends a phrase as a break word
# does: "sets his feet, rope over the lip" gives the actor feet, not a rope.
_TOKEN = re.compile(r"[a-z]+(?:['’-][a-z]+)*|[,;:.!?()\"“”—–-]")
_POSSESSIVE_ENDING = re.compile(r"['’]s?$")


def unheld_thing(action: str, actor: str, encounter: Encounter) -> str | None:
    """The thing `action` calls `actor`'s own that nothing in the scene is, as the action words
    it ("his knife"); None when it names none, or the scene holds each it names, and for a beat
    the challenge acts."""
    if actor not in encounter.forward_ids and actor != CREW_ACTOR:
        return None
    things = encounter.setting.words.carried_things
    names = [item.name.lower() for item in _scene_items(encounter)]
    words = _TOKEN.findall(action.lower())
    for position, word in enumerate(words):
        if word not in _POSSESSIVES:
            continue
        thing = _first_thing(words[position + 1 : position + 1 + _WINDOW], things)
        if thing is not None and not any(thing in name for name in names):
            return f"{word} {thing}"
    return None


def _scene_items(encounter: Encounter) -> Iterator[Item]:
    """The items in the scene: what the forward members carry, and what the list's entries give."""
    yield from (item for member in encounter.forward for item in member.items)
    yield from encounter.spoils


def _first_thing(words: list[str], things: frozenset[str]) -> str | None:
    """The first word for one of the `things` a walker carries among `words`, as its singular,
    before any phrase break or punctuation; None if there is none. A hyphenated word names its
    last part: a "salt-knife" is a knife, "rope-burned" palms are no rope."""
    for word in words:
        if word in _PHRASE_BREAKS or not word[0].isalpha():
            return None
        thing = _singular(_POSSESSIVE_ENDING.sub("", word).rsplit("-", 1)[-1], things)
        if thing in things:
            return thing
    return None


def _singular(word: str, things: frozenset[str]) -> str:
    """The word's singular, for the plurals a carried thing takes (knives, torches, beads)."""
    if word == "knives":
        return "knife"
    for ending in ("es", "s"):
        if word.endswith(ending) and word[: -len(ending)] in things:
            return word[: -len(ending)]
    return word
