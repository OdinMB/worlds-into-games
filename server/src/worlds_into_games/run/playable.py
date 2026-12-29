"""Whether a run can be played in a world. The server asks once at its start and the world tools
before they write anything, so both judge a world alike and none of its trouble waits for a player
(ADR-0052)."""

from collections.abc import Sequence
from pathlib import Path

from worlds_into_games.arbiter import example_problems
from worlds_into_games.content.library import Content
from worlds_into_games.content.loader import load_content, setting_dir
from worlds_into_games.content.problems import Problem
from worlds_into_games.run.roll import shortages

__all__ = ["Unplayable", "playable_content"]


class Unplayable(ValueError):
    """A world whose files can all be read and in which no run can be played: what it lacks for one,
    and what is wrong with its example."""

    def __init__(self, name: str, lacking: Sequence[str], example: Sequence[Problem]) -> None:
        self.lacking = tuple(lacking)
        self.example = tuple(example)
        listed = "\n".join(f"  {reason}" for reason in (*self.lacking, *self.example))
        super().__init__(f"no run can be played in the setting {name!r}:\n{listed}")


def playable_content(worlds_dir: Path, name: str) -> Content:
    """The world called `name` in `worlds_dir`, ready for a run: `ValueError` for one that is not
    there, `ContentError` for one that cannot be read, and `Unplayable` for one that lacks something
    for a run or whose example cannot be shown to the arbiter."""
    content = load_content(setting_dir(worlds_dir, name))
    lacking, example = shortages(content), example_problems(content)
    if lacking or example:
        raise Unplayable(name, lacking, example)
    return content
