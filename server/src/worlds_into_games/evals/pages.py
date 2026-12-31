"""An episode as the storybook's pages in plain text, for a person to read: the scene the player
committed to, then who acts and what is said beat by beat, each picture's one-line description in
its place, the aftermath, and the reveal page, which names each turn's pick by its entry's name and
kind on the encounter's list (or none), what decided the encounter, and its decisive pieces.

Ids become the names the encounter gives them; an id it does not know stays as it is. Read from a
recorded episode's JSON (`records.CallRecord.episode`), which outlives schema changes.
"""

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from worlds_into_games.arbiter.encounter import CREW_ACTOR, Encounter
from worlds_into_games.content.models import ConsequenceEntry

__all__ = ["episode_pages", "json_list", "piece_names", "scene"]

# A recorded episode as JSON.
_Json = Mapping[str, Any]


def scene(encounter: Encounter) -> list[str]:
    """The threshold as the player met it, and what they committed: the challenge, the conditions,
    who steps forward with what stance and items, the rite and the customs."""
    lines = [f"**{encounter.challenge.name}.** {encounter.challenge.opening}", ""]
    if encounter.conditions:
        names = ", ".join(active.condition.name for active in encounter.conditions)
        lines.append(f"- Conditions: {names}.")
    for member in encounter.forward:
        items = ", ".join(item.name for item in member.items) or "nothing"
        stance = "no stance" if member.stance is None else member.stance.name
        lines.append(f"- {member.crew.name} steps forward ({stance}), carrying {items}.")
    words = encounter.setting.words
    if encounter.rite:
        lines.append(f"- {words.the_rite.capitalize()}: {encounter.rite.name}.")
    if encounter.customs:
        names = ", ".join(custom.name for custom in encounter.customs)
        lines.append(f"- {words.customs.capitalize()}: {names}.")
    return lines


def episode_pages(episode: _Json, encounter: Encounter) -> list[str]:
    """`episode` as readable pages: its turns, aftermath and reveal page."""
    names = piece_names(encounter)
    pictures = {picture.id: picture.description for picture in encounter.pictures}

    def name(piece: object) -> str:
        return names.get(str(piece), str(piece))

    lines: list[str] = []
    for number, turn in enumerate(json_list(episode.get("turns")), start=1):
        lines += [f"#### Turn {number}: {turn.get('title') or ''}", ""]
        for beat in json_list(turn.get("beats")):
            lines += _beat(beat, name, pictures)
        lines.append("")
    aftermath: _Json = episode.get("aftermath") or {}
    lines += ["#### Aftermath", "", str(aftermath.get("epilogue") or ""), ""]
    lines.append(f"- Picture: {_picture(aftermath.get('picture'), pictures)}")
    lines += [
        f'- {name(said.get("member"))}: "{said.get("line") or ""}"'
        for said in json_list(aftermath.get("debrief"))
    ]
    judgement: _Json = episode.get("judgement") or {}
    decisive = [
        name(piece.get("piece"))
        for piece in json_list(judgement.get("pieces"))
        if piece.get("effect") == "decisive"
    ]
    entries = {entry.id: entry for entry in encounter.consequences}
    lines += ["", "#### Reveal", ""]
    lines += [
        f"- Turn {number}: {_pick(turn, entries, name)}"
        for number, turn in enumerate(json_list(judgement.get("turns")), start=1)
    ]
    lines += [f"- Deciding: {line}" for line in judgement.get("deciding") or []]
    lines.append(f"- Decisive: {', '.join(decisive) or 'none named'}")
    return lines


def _pick(
    turn: _Json, entries: Mapping[str, ConsequenceEntry], name: Callable[[object], str]
) -> str:
    """A judged turn's pick: its entry's name and kind, with what it falls on, or none. An entry
    the encounter does not list keeps its id."""
    picked = turn.get("consequence")
    if not picked:
        return "none"
    entry = entries.get(str(picked))
    if entry is None:
        return str(picked)
    target = turn.get("target")
    on = f", on {name(target)}" if target else ""
    return f"{entry.name} ({entry.severity}{on})"


def piece_names(encounter: Encounter) -> dict[str, str]:
    """The name of every id the episode may cite: the challenge, the crew as a whole, every roster
    member, the forward members' items, the rite and the customs."""
    names = {encounter.challenge.id: encounter.challenge.name, CREW_ACTOR: "The crew"}
    for member in (*encounter.forward, *encounter.back_row):
        names[member.id] = member.crew.name
    for member in encounter.forward:
        names.update((item.id, item.name) for item in member.items)
    if encounter.rite:
        names[encounter.rite.id] = encounter.rite.name
    names.update((custom.id, custom.name) for custom in encounter.customs)
    return names


def _beat(beat: _Json, name: Callable[[object], str], pictures: Mapping[str, str]) -> list[str]:
    target = f" -> {name(beat['target'])}" if beat.get("target") else ""
    item = f", with {name(beat['item'])}" if beat.get("item") else ""
    lines = [
        f"- **{name(beat.get('actor'))}** {beat.get('action') or ''}{target}{item}: "
        f'"{beat.get("line") or ""}"'
    ]
    shown = [_picture(picture, pictures) for picture in beat.get("pictures") or []]
    if shown:
        lines.append(f"  - Pictures: {' | '.join(shown)}")
    lit = [name(piece) for piece in beat.get("lights") or []]
    if lit:
        lines.append(f"  - Lights up: {', '.join(lit)}")
    if beat.get("close_up"):
        lines.append(f"  - Close-up: {name(beat['close_up'])}")
    return lines


def _picture(picture_id: object, pictures: Mapping[str, str]) -> str:
    return f"[{pictures.get(str(picture_id), str(picture_id))}]"


def json_list(value: object) -> Sequence[_Json]:
    """A JSON list of objects, or none."""
    if not isinstance(value, list):
        return []
    return [entry for entry in value if isinstance(entry, Mapping)]
