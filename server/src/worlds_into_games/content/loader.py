"""Reads one setting's files into checked `Content`, or raises every problem found at once.

A setting is a folder: `challenges/<challenge id>.yaml` with one challenge each (its consequence
entries included), one list file per other kind, `wounds.yaml` holding the generic wound cards,
and the setting's own texts (`content.setting`): `world.md`, `guidance.md`, `setting.yaml` and the
optional `example.yaml` and `book.yaml`. Problems are found in two rounds: first each file's shape,
then, once every file has its shape, the rules over the whole setting (`content.checks`). A broken
file therefore never shows up a second time as references to nothing elsewhere.

A YAML file the setting has no place for is a problem, since a misspelt challenge would otherwise
go missing in silence. Any other file is ignored, a README or a picture; a misspelt text file
shows as the right one missing.
"""

import hashlib
import os
from collections.abc import Sequence
from pathlib import Path, PurePosixPath

from loguru import logger

from worlds_into_games.content.book import BOOK_FILE
from worlds_into_games.content.checks import find_problems
from worlds_into_games.content.library import Content, Entry, expand
from worlds_into_games.content.models import (
    Challenge,
    Condition,
    CrewMember,
    Custom,
    Item,
    MoodPlate,
    Piece,
    RestingPlace,
    Rite,
    Stance,
    WoundCard,
)
from worlds_into_games.content.problems import Problem, extend_path
from worlds_into_games.content.reading import document_in, validated
from worlds_into_games.content.setting import (
    OPTIONAL_SETTING_FILES,
    REQUIRED_SETTING_FILES,
    read_setting,
)
from worlds_into_games.settings import DEFAULT_SETTING, DEFAULT_WORLDS_DIR

__all__ = [
    "CHALLENGES_DIR",
    "DEFAULT_SETTING_DIR",
    "Content",
    "ContentError",
    "Problem",
    "load_content",
    "setting_dir",
]

# Salt Caravan's folder, for the bake-off, the harness and the tests, which play it whatever the
# environment says.
DEFAULT_SETTING_DIR = DEFAULT_WORLDS_DIR / DEFAULT_SETTING

CHALLENGES_DIR = "challenges"
_LIST_FILES: dict[str, type[Piece]] = {
    "crew.yaml": CrewMember,
    "items.yaml": Item,
    "rites.yaml": Rite,
    "customs.yaml": Custom,
    "stances.yaml": Stance,
    "conditions.yaml": Condition,
    "moods.yaml": MoodPlate,
    "wounds.yaml": WoundCard,
    "resting_places.yaml": RestingPlace,
}
_REQUIRED_FILES = sorted((*_LIST_FILES, *REQUIRED_SETTING_FILES))
_SETTING_FILES = frozenset((*REQUIRED_SETTING_FILES, *OPTIONAL_SETTING_FILES))
_YAML_SUFFIXES = {".yaml", ".yml"}


class ContentError(Exception):
    """A setting that cannot be loaded, carrying every problem found in it."""

    def __init__(self, root: Path, problems: Sequence[Problem]) -> None:
        self.root = root
        self.problems = tuple(problems)
        listed = "\n".join(f"  {problem}" for problem in self.problems)
        super().__init__(f"{len(self.problems)} problem(s) in the content at {root}:\n{listed}")


def setting_dir(worlds_dir: Path, name: str) -> Path:
    """The folder of the setting called `name` among the worlds in `worlds_dir`; `ValueError`
    naming those there are if none is."""
    if not worlds_dir.is_dir():
        raise ValueError(f"WORLDS_DIR names no folder: there is no {worlds_dir.absolute()}")
    folders = {path.name: path for path in worlds_dir.iterdir() if path.is_dir()}
    if name not in folders:
        raise ValueError(
            f"there is no setting {name!r}: {worlds_dir} holds {', '.join(sorted(folders))}, and "
            f"SETTING and site.json name one by its folder"
        )
    return folders[name]


def load_content(root: Path) -> Content:
    """Load the setting in `root`, or raise `ContentError` listing every problem in it."""
    files, problems = _layout(root)
    raw = {name: (root / name).read_bytes() for name in files}
    # Made absolute, since "." has no name of its own, but not resolved: a world that is a link is
    # called what the folder of worlds calls it, as `SETTING` and a run's `world` do.
    setting = read_setting(Path(os.path.abspath(root)).name, raw, problems)
    roots = [
        entry
        for name, data in raw.items()
        if name not in _SETTING_FILES
        for entry in _parse(name, data, problems)
    ]
    # Without a problem there is always a setting: a file missing or unread is one.
    if problems or setting is None:
        raise ContentError(root, problems)
    entries = expand(roots)
    problems = find_problems(entries)
    if problems:
        raise ContentError(root, problems)
    logger.debug("Loaded {} content pieces from {}", len(entries), root)
    return Content(entries, _hash(raw), setting)


def _layout(root: Path) -> tuple[list[str], list[Problem]]:
    """The setting's files in sorted order, plus a problem for each required file that is missing
    and each YAML file the layout has no place for."""
    names = sorted(path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file())
    present = [
        name
        for name in names
        if name in _SETTING_FILES or PurePosixPath(name).suffix in _YAML_SUFFIXES
    ]
    problems = [
        Problem(name, "", "missing; every world has this file")
        for name in _REQUIRED_FILES
        if name not in present
    ]
    files: list[str] = []
    for name in present:
        if name in _LIST_FILES or name in _SETTING_FILES or _is_challenge_file(name):
            files.append(name)
        else:
            problems.append(
                Problem(
                    name,
                    "",
                    f"a world has no place for this file; its texts go in "
                    f"{', '.join(sorted({*_REQUIRED_FILES, *_SETTING_FILES}))} or "
                    f"{CHALLENGES_DIR}/<challenge id>.yaml",
                )
            )
    return files, problems


def _is_challenge_file(name: str) -> bool:
    path = PurePosixPath(name)
    return path.parent == PurePosixPath(CHALLENGES_DIR) and path.suffix == ".yaml"


def _parse(name: str, data: bytes, problems: list[Problem]) -> list[Entry]:
    """The top-level pieces in one file, each with its place; adds the file's shape problems."""
    document = document_in(name, data, problems)
    if document is None:
        return []
    if name in _LIST_FILES:
        return _parse_list(name, _LIST_FILES[name], document, problems)
    return _parse_challenge(name, document, problems)


def _parse_challenge(name: str, document: object, problems: list[Problem]) -> list[Entry]:
    challenge = validated(Challenge, document, name, "", problems)
    if challenge is None:
        return []
    if PurePosixPath(name).stem != challenge.id:
        problems.append(
            Problem(
                name,
                "id",
                f"a challenge file is named after its challenge's id, so this one belongs in "
                f"{CHALLENGES_DIR}/{challenge.id}.yaml",
            )
        )
    return [Entry(challenge, name, "")]


def _parse_list(
    name: str, model: type[Piece], document: object, problems: list[Problem]
) -> list[Entry]:
    if not isinstance(document, list):
        problems.append(Problem(name, "", 'must be a list, each entry starting with "- "'))
        return []
    entries: list[Entry] = []
    for index, item in enumerate(document):
        path = extend_path("", index)
        piece = validated(model, item, name, path, problems)
        if piece is not None:
            entries.append(Entry(piece, name, path))
    return entries


def _hash(files: dict[str, bytes]) -> str:
    """Of every file but the book, whose sentences no run depends on."""
    digest = hashlib.sha256()
    for name in sorted(files.keys() - {BOOK_FILE}):
        digest.update(files[name])
    return digest.hexdigest()
