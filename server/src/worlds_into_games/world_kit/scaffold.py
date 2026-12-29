"""A new world: a small, whole one that plays at once, in which each text says what belongs in its
place (`template/`). Its author replaces them one by one and can play at any time."""

import re
from pathlib import Path

import yaml

from worlds_into_games.content.book import BOOK_FILE, BookWords, default_title
from worlds_into_games.content.loader import CHALLENGES_DIR
from worlds_into_games.run.roll import ROAD_LENGTH
from worlds_into_games.settings import ARBITER_MODES, PLAIN_NAME, is_plain_name

__all__ = ["NameRefused", "new_world"]

_TEMPLATE = Path(__file__).parent / "template"
_CHALLENGE = "challenge.yaml"
# The items somebody starts with, one of which each encounter knows.
_STARTING_ITEMS = 5
# Names Windows keeps for devices, whatever the case.
_WINDOWS_OWN = re.compile(r"con|prn|aux|nul|com[0-9]|lpt[0-9]")


class NameRefused(Exception):
    """A name no new world can have, and why."""


def new_world(worlds_dir: Path, name: str) -> None:
    """Write a new world called `name`."""
    _refuse_a_bad_name(worlds_dir, name)
    folder = worlds_dir / name
    (folder / CHALLENGES_DIR).mkdir(parents=True)
    for source in sorted(_TEMPLATE.iterdir()):
        if source.name == _CHALLENGE:
            continue
        text = source.read_text(encoding="utf-8")
        _write(folder / source.name, _book(text, name) if source.name == BOOK_FILE else text)
    challenge = (_TEMPLATE / _CHALLENGE).read_text(encoding="utf-8")
    for number in range(1, ROAD_LENGTH + 1):
        item = (number - 1) % _STARTING_ITEMS + 1
        text = challenge.replace("@n@", str(number)).replace("@item@", str(item))
        _write(folder / CHALLENGES_DIR / f"encounter-{number}.yaml", text)


def _refuse_a_bad_name(worlds_dir: Path, name: str) -> None:
    if not is_plain_name(name):
        near = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        usable = is_plain_name(near) and _taken_word(near) is None
        instead = f", such as {near}" if usable else ""
        raise NameRefused(f"{name} can't be a world's name. Use {PLAIN_NAME}{instead}.")
    if (why := _taken_word(name)) is not None:
        raise NameRefused(f"{name} can't be a world's name: {why}.")
    # In any case, since Windows and macOS take two spellings for one folder.
    if worlds_dir.is_dir() and name in {path.name.lower() for path in worlds_dir.iterdir()}:
        raise NameRefused(f"There is already a worlds/{name}/. Choose another name.")


def _taken_word(name: str) -> str | None:
    """What the word `name` means already."""
    if name in ARBITER_MODES:
        return f"`npm run dev -- {name}` already says who tells the stories"
    if _WINDOWS_OWN.fullmatch(name):
        return "Windows allows no folder called that"
    return None


def _book(text: str, name: str) -> str:
    """The book's file, with the game's own sentences written out as they are without it."""
    words = [
        "#  " + yaml.safe_dump({key: said}, allow_unicode=True, width=1000).strip()
        for key, said in BookWords().model_dump().items()
    ]
    return (
        text.replace("@title@", default_title(name))
        .replace("@world@", name)
        .replace("@words@", "\n".join(words))
    )


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")
