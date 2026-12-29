"""The texts of a world that its author has not written yet: `new` begins each with `TO WRITE` and
says what belongs there."""

from dataclasses import dataclass
from pathlib import Path

from worlds_into_games.content.setting import GUIDANCE_FILE, WORLD_FILE
from worlds_into_games.world_kit.places import Place, texts

__all__ = ["MARK", "Unwritten", "unwritten"]

MARK = "TO WRITE"


@dataclass(frozen=True)
class Unwritten:
    file: str
    place: Place


def unwritten(folder: Path) -> list[Unwritten]:
    """Each text that still holds the mark in the world in `folder`, whose files can be read."""
    found = [
        *_in_prose(WORLD_FILE, (folder / WORLD_FILE).read_text(encoding="utf-8-sig")),
        *_in_prose(GUIDANCE_FILE, (folder / GUIDANCE_FILE).read_text(encoding="utf-8-sig")),
    ]
    for path in sorted(folder.rglob("*.yaml")):
        # A folder may be called so, and an editor's lock file is a link to nothing.
        if path.suffix != ".yaml" or not path.is_file():
            continue
        file = path.relative_to(folder).as_posix()
        marked = (place for place, text in texts(path.read_text("utf-8-sig")) if MARK in text)
        found += [Unwritten(file, place) for place in marked]
    return found


def _in_prose(file: str, text: str) -> list[Unwritten]:
    """The marked lines, each under its heading."""
    heading = ""
    found: list[Unwritten] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if line.startswith("## "):
            heading = line.removeprefix("## ").strip()
        elif MARK in line:
            found.append(Unwritten(file, Place(number, heading)))
    return found
