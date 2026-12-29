"""What a setting is beyond its pieces: how its world works, how the arbiter judges and tells in
it, the words the game uses in its own sentences, and one encounter told well (ADR-0052); and how
its book looks and speaks (`content.book`).

All but the book go into fixed places of the engine's prompt (`arbiter.prompt`), so the files say
what belongs to the world, and never which rules the server enforces. Each text is stripped of its
outer blank lines and otherwise sent as written.
"""

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Annotated, Any

from pydantic import BaseModel, StringConstraints

from worlds_into_games.content.book import BOOK_FILE, Book, read_book
from worlds_into_games.content.fields import Line, Strict
from worlds_into_games.content.problems import Problem
from worlds_into_games.content.reading import document_in, text_in, validated

__all__ = [
    "EXAMPLE_FILE",
    "OPTIONAL_SETTING_FILES",
    "REQUIRED_SETTING_FILES",
    "Example",
    "Guidance",
    "Setting",
    "SettingWords",
    "read_setting",
]

_WORLD = "world.md"
_GUIDANCE = "guidance.md"
_WORDS = "setting.yaml"
EXAMPLE_FILE = "example.yaml"
REQUIRED_SETTING_FILES = (_WORLD, _GUIDANCE, _WORDS)
OPTIONAL_SETTING_FILES = (EXAMPLE_FILE, BOOK_FILE)

# One lower-case word without a hyphen, since a beat's words are read that way
# (`arbiter.held_things`); written any other way it would never match.
Thing = Annotated[str, StringConstraints(pattern=r"^[a-z]+$")]


@dataclass(frozen=True)
class Guidance:
    """How the arbiter judges and tells in this world: the four sections of `guidance.md`."""

    player: str
    judging: str
    reach: str
    voice: str


class SettingWords(Strict):
    """The setting's words in the engine's own sentences. `setting.yaml` says of each where it
    goes."""

    company: Line
    crew: Line
    given: Line
    store_full: Line
    carried_things: frozenset[Thing]


class Example(Strict):
    """The worked example as written: an encounter and an episode for it, checked against the
    arbiter's own models before the prompt is built (`arbiter.worked_example`)."""

    encounter: dict[str, Any]
    episode: dict[str, Any]


@dataclass(frozen=True, eq=False)
class Setting:
    """One loaded setting's texts. Two are equal only when they are the same object, so whatever
    is built from one can be kept by it."""

    world: str
    guidance: Guidance
    words: SettingWords
    # What the arbiter is never told: how the world's book looks and speaks.
    book: Book
    example: Example | None = None


def read_setting(
    name: str, files: Mapping[str, bytes], problems: list[Problem]
) -> Setting | None:
    """The setting in the folder `name` from its `files` (each file's bytes by its name), or None
    after adding every problem in those that are there. A missing required file is the caller's to
    report."""
    world = text_in(_WORLD, files[_WORLD], problems) if _WORLD in files else None
    guidance = _guidance(files[_GUIDANCE], problems) if _GUIDANCE in files else None
    words = _model(SettingWords, _WORDS, files, problems)
    example = _model(Example, EXAMPLE_FILE, files, problems)
    book = read_book(name, files, problems)
    if world is None or guidance is None or words is None or book is None:
        return None
    return Setting(world=world, guidance=guidance, words=words, book=book, example=example)


def _model[M: BaseModel](
    model: type[M], name: str, files: Mapping[str, bytes], problems: list[Problem]
) -> M | None:
    if name not in files:
        return None
    document = document_in(name, files[name], problems)
    return None if document is None else validated(model, document, name, "", problems)


# --- guidance.md ----------------------------------------------------------------------------------


def _one_line(text: str) -> str | None:
    return "must be one paragraph on one line" if "\n" in text else None


def _one_rule_a_line(text: str) -> str | None:
    if all(line.startswith("- ") for line in text.split("\n")):
        return None
    return "must be a list, one rule a line, each starting with '- '"


# Each heading, the field its section fills, and what is wrong with a section's shape, if anything.
_SECTIONS: dict[str, tuple[str, Callable[[str], str | None]]] = {
    "## Who the player is": ("player", _one_line),
    "## How this world judges": ("judging", _one_rule_a_line),
    "## What the crew have": ("reach", _one_line),
    "## How the story sounds": ("voice", _one_line),
}


def _guidance(data: bytes, problems: list[Problem]) -> Guidance | None:
    """The four sections. What stands before the first heading is for people and is left out."""
    text = text_in(_GUIDANCE, data, problems)
    if text is None:
        return None
    found: dict[str, str] = {}
    wrong: list[Problem] = []
    # The first part is the introduction, or empty where the file starts with a heading.
    for part in re.split(r"^(?=## )", text, flags=re.MULTILINE)[1:]:
        first, _, body = part.partition("\n")
        heading = first.rstrip()
        if heading not in _SECTIONS:
            known = ", ".join(repr(known) for known in _SECTIONS)
            wrong.append(Problem(_GUIDANCE, heading, f"is no heading of this file; it has {known}"))
        elif heading in found:
            wrong.append(Problem(_GUIDANCE, heading, "stands here twice"))
        else:
            found[heading] = body.strip()
    fields: dict[str, str] = {}
    for heading, (field, shape_problem) in _SECTIONS.items():
        section = found.get(heading)
        if section is None:
            message = "missing; every setting's guidance has this heading"
        elif not section:
            message = "is empty"
        else:
            message = shape_problem(section)
            fields[field] = section
        if message is not None:
            wrong.append(Problem(_GUIDANCE, heading, message))
    if wrong:
        problems.extend(wrong)
        return None
    return Guidance(**fields)
