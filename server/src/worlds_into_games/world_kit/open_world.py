"""One world opened for its tools: its content where a run can be played in it, and otherwise all
that stands in the way, each with the file and the line its author finds it at. What is in the way
is the server's judgement at its start (`run.playable`); only the wording is for authors."""

from collections.abc import Sequence
from difflib import get_close_matches
from pathlib import Path

from worlds_into_games.content.library import Content
from worlds_into_games.content.loader import ContentError
from worlds_into_games.content.problems import Problem, where
from worlds_into_games.run.playable import Unplayable, playable_content
from worlds_into_games.settings import PLAIN_NAME, is_plain_name
from worlds_into_games.world_kit.places import place_of

__all__ = ["NoSuchWorld", "Stopped", "open_world", "world_names"]


class NoSuchWorld(Exception):
    """No world of that name, or no name a world can have."""


class Stopped(Exception):
    """A world in which no run can be played."""

    def __init__(self, name: str, reasons: Sequence[str], *, first_look: bool) -> None:
        self.reasons = tuple(reasons)
        listed = "\n".join(f"  {reason}" for reason in self.reasons)
        # The references between files and the size are looked at only once every file can be read.
        more = "\nThere may be more to see once this is settled." if first_look else ""
        super().__init__(f"{name} can't be played yet. In worlds/{name}/:\n{listed}{more}")


def world_names(worlds_dir: Path) -> list[str]:
    """The worlds there are, by their folders' names."""
    if not worlds_dir.is_dir():
        return []
    return sorted(path.name for path in worlds_dir.iterdir() if path.is_dir())


def open_world(worlds_dir: Path, name: str) -> Content:
    """The world called `name`; `NoSuchWorld`, or `Stopped` where no run can be played in it."""
    names = world_names(worlds_dir)
    if name not in names:
        raise NoSuchWorld(_not_there(name, names))
    if not is_plain_name(name):
        raise NoSuchWorld(f"worlds/{name}/ can't be played: name the folder with {PLAIN_NAME}.")
    try:
        return playable_content(worlds_dir, name)
    except ContentError as error:
        reasons = [_located(worlds_dir / name, problem) for problem in error.problems]
        raise Stopped(name, reasons, first_look=True) from error
    except Unplayable as error:
        example = [_located(worlds_dir / name, problem) for problem in error.example]
        raise Stopped(name, [*error.lacking, *example], first_look=False) from error


def _not_there(name: str, names: Sequence[str]) -> str:
    there = f"There are: {', '.join(names)}." if names else "There is none yet."
    said = f"There is no world called {name} in worlds/. {there}"
    if near := get_close_matches(name, names, n=1):
        return f"{said} Did you mean {near[0]}?"
    if is_plain_name(name):
        return f"{said}\nTo start it: npm run world -- new {name}"
    return said


def _located(folder: Path, problem: Problem) -> str:
    """The problem, with the lines it speaks of."""
    said = f"{_at(folder, problem.file, problem.path)}: {problem.message}"
    if problem.first is not None:
        said += f" (first in {_at(folder, *problem.first)})"
    return said


def _at(folder: Path, file: str, path: str) -> str:
    """The place with its line, where its file is YAML and can be read as such."""
    source = folder / file
    if path and source.suffix == ".yaml" and source.is_file():
        place = place_of(source.read_text(encoding="utf-8-sig"), path)
        if place is not None:
            return f"{file}, {place}"
    return where(file, path)
