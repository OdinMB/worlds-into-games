"""Whether a run can be played in a world. The server asks once at its start and the world tools
before they write anything, so both judge a world alike and none of its trouble waits for a player
(ADR-0052)."""

from pathlib import Path

from worlds_into_games.arbiter import example_problems
from worlds_into_games.content.library import Content
from worlds_into_games.content.loader import load_content, setting_dir
from worlds_into_games.run.roll import shortages

__all__ = ["playable_content"]


def playable_content(worlds_dir: Path, name: str) -> Content:
    """The world called `name` in `worlds_dir`, ready for a run: `ValueError` for one that is not
    there and `ContentError` for one that cannot be read, then `ValueError` listing both what it
    lacks for a run and why its example cannot be shown to the arbiter."""
    content = load_content(setting_dir(worlds_dir, name))
    wrong = [*shortages(content), *map(str, example_problems(content))]
    if wrong:
        listed = "\n".join(f"  {reason}" for reason in wrong)
        raise ValueError(f"no run can be played in the setting {name!r}:\n{listed}")
    return content
