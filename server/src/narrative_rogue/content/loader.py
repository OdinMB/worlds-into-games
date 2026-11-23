"""Reads one setting's YAML files into checked `Content`, or raises every problem found at once.

A setting is a folder: `challenges/<challenge id>.yaml` with one challenge each,
`consequences.yaml` (the consequence kinds and the generic wound cards), and one list file per
other kind. Problems are found in two rounds: first each file's shape, then, once every file has
its shape, the rules over the whole setting (`content.checks`). A broken file therefore never
shows up a second time as references to nothing elsewhere.
"""

import hashlib
from collections.abc import Sequence
from pathlib import Path, PurePosixPath

import yaml
from loguru import logger
from pydantic import BaseModel, ValidationError

from narrative_rogue.content.checks import Problem, find_problems
from narrative_rogue.content.library import Content, Entry, expand, extend_path
from narrative_rogue.content.models import (
    Challenge,
    Condition,
    ConsequencesFile,
    CrewMember,
    Custom,
    Item,
    MoodPlate,
    Piece,
    Rite,
    Stance,
)

__all__ = ["DEFAULT_SETTING_DIR", "Content", "ContentError", "Problem", "load_content"]

DEFAULT_SETTING_DIR = Path(__file__).resolve().parent / "data" / "salt_caravan"

CHALLENGES_DIR = "challenges"
CONSEQUENCES_FILE = "consequences.yaml"
_LIST_FILES: dict[str, type[Piece]] = {
    "crew.yaml": CrewMember,
    "items.yaml": Item,
    "rites.yaml": Rite,
    "customs.yaml": Custom,
    "stances.yaml": Stance,
    "conditions.yaml": Condition,
    "moods.yaml": MoodPlate,
}
_REQUIRED_FILES = sorted([*_LIST_FILES, CONSEQUENCES_FILE])
_YAML_SUFFIXES = {".yaml", ".yml"}


class ContentError(Exception):
    """A setting that cannot be loaded, carrying every problem found in it."""

    def __init__(self, root: Path, problems: Sequence[Problem]) -> None:
        self.root = root
        self.problems = tuple(problems)
        listed = "\n".join(f"  {problem}" for problem in self.problems)
        super().__init__(f"{len(self.problems)} problem(s) in the content at {root}:\n{listed}")


def load_content(root: Path) -> Content:
    """Load the setting in `root`, or raise `ContentError` listing every problem in it."""
    files, problems = _layout(root)
    raw = {name: (root / name).read_bytes() for name in files}
    roots = [entry for name, data in raw.items() for entry in _parse(name, data, problems)]
    if problems:
        raise ContentError(root, problems)
    entries = expand(roots)
    problems = find_problems(entries)
    if problems:
        raise ContentError(root, problems)
    logger.debug("Loaded {} content pieces from {}", len(entries), root)
    return Content(entries, _hash(raw))


def _layout(root: Path) -> tuple[list[str], list[Problem]]:
    """The setting's content files in sorted order, plus a problem for each required file that
    is missing and each YAML file the layout has no place for."""
    present = sorted(
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() and path.suffix in _YAML_SUFFIXES
    )
    problems = [
        Problem(name, "", "missing; every setting has this file")
        for name in _REQUIRED_FILES
        if name not in present
    ]
    files: list[str] = []
    for name in present:
        if name in _LIST_FILES or name == CONSEQUENCES_FILE or _is_challenge_file(name):
            files.append(name)
        else:
            problems.append(
                Problem(
                    name,
                    "",
                    f"the setting has no place for this file; content goes in "
                    f"{', '.join(_REQUIRED_FILES)} or {CHALLENGES_DIR}/<challenge id>.yaml",
                )
            )
    return files, problems


def _is_challenge_file(name: str) -> bool:
    path = PurePosixPath(name)
    return path.parent == PurePosixPath(CHALLENGES_DIR) and path.suffix == ".yaml"


def _parse(name: str, data: bytes, problems: list[Problem]) -> list[Entry]:
    """The top-level pieces in one file, each with its place; adds the file's shape problems."""
    try:
        document: object = yaml.safe_load(data.decode("utf-8"))
    except (UnicodeDecodeError, yaml.YAMLError) as error:
        problems.append(Problem(name, "", f"not readable as UTF-8 YAML: {error}"))
        return []
    if name == CONSEQUENCES_FILE:
        return _parse_consequences(name, document, problems)
    if name in _LIST_FILES:
        return _parse_list(name, _LIST_FILES[name], document, problems)
    return _parse_challenge(name, document, problems)


def _parse_challenge(name: str, document: object, problems: list[Problem]) -> list[Entry]:
    challenge = _validate(Challenge, document, name, "", problems)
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


def _parse_consequences(name: str, document: object, problems: list[Problem]) -> list[Entry]:
    parsed = _validate(ConsequencesFile, document, name, "", problems)
    if parsed is None:
        return []
    kinds = [Entry(kind, name, extend_path("kinds", i)) for i, kind in enumerate(parsed.kinds)]
    cards = [
        Entry(card, name, extend_path("wound_cards", i))
        for i, card in enumerate(parsed.wound_cards)
    ]
    return kinds + cards


def _parse_list(
    name: str, model: type[Piece], document: object, problems: list[Problem]
) -> list[Entry]:
    if not isinstance(document, list):
        problems.append(Problem(name, "", f"must be a list of {model.__name__} entries"))
        return []
    entries: list[Entry] = []
    for index, item in enumerate(document):
        path = extend_path("", index)
        piece = _validate(model, item, name, path, problems)
        if piece is not None:
            entries.append(Entry(piece, name, path))
    return entries


def _validate[M: BaseModel](
    model: type[M], data: object, file: str, path: str, problems: list[Problem]
) -> M | None:
    """`data` as a `model`, or None after adding one problem per validation error."""
    try:
        return model.model_validate(data)
    except ValidationError as error:
        problems.extend(
            Problem(file, extend_path(path, *detail["loc"]), detail["msg"])
            for detail in error.errors()
        )
        return None


def _hash(files: dict[str, bytes]) -> str:
    digest = hashlib.sha256()
    for name in sorted(files):
        digest.update(files[name])
    return digest.hexdigest()
