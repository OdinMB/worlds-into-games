"""The tools for whoever makes a world: `npm run world -- <command> <world>` (`scripts/world.mjs`),
or `python -m worlds_into_games.world_kit <command> <world>`. A world is a folder's name in the
folder of worlds, as for the server (`WORLDS_DIR`).

Commands take plain words and no flags, which every shell and npm pass on as they are. Exit codes: 0
done; 1 it could not be done, or the world cannot be played, with the reasons on stderr and nothing
written; 2 no command that exists.
"""

import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from worlds_into_games.logging import setup_logging
from worlds_into_games.settings import get_settings
from worlds_into_games.world_kit.assets import assets
from worlds_into_games.world_kit.check import report
from worlds_into_games.world_kit.client_file import CLIENT_FILE, write_client_file
from worlds_into_games.world_kit.on_disk import files_in, missing
from worlds_into_games.world_kit.open_world import NoSuchWorld, Stopped, open_world, world_names
from worlds_into_games.world_kit.prompts import PROMPTS_FILE, prompts, ready
from worlds_into_games.world_kit.scaffold import NameRefused, new_world

__all__ = ["main"]

USAGE = """\
npm run world -- new <name>      start a world of your own, which plays at once
npm run world -- check <name>    see what is wrong with it and what is still to do
npm run world -- prompts <name>  get a prompt for each picture and sound that is not there yet
npm run world -- build <name>    write the file the page reads; `npm run dev` does it for you"""


def _new(worlds: Path, name: str) -> str:
    new_world(worlds, name)
    write_client_file(worlds / name, open_world(worlds, name))
    return (
        f"Your world is in worlds/{name}/. It can be played as it is:\n\n"
        f"  npm run dev -- rehearsal {name}\n\n"
        "The stories are placeholders then, which cost nothing, and the game draws each picture "
        "itself.\n\n"
        "Every text that is yours to write starts with TO WRITE and says what belongs there. "
        "Replace them one by one, in any text editor: world.md first, then crew.yaml, then one "
        "file in challenges/. While the game runs, it takes on each file as you save it.\n\n"
        "stances.yaml, setting.yaml and book.yaml are ready to use, and yours to change.\n\n"
        f"  npm run world -- check {name}      what is wrong and what is still to do\n"
        f"  npm run world -- prompts {name}    prompts for pictures and sounds"
    )


def _check(worlds: Path, name: str) -> str:
    return str(report(worlds, name))


def _prompts(worlds: Path, name: str) -> str:
    content = open_world(worlds, name)
    folder = worlds / name
    wanted = missing(files_in(folder), assets(content))
    if not wanted:
        # What an earlier run left would ask for pictures that are there.
        (folder / PROMPTS_FILE).unlink(missing_ok=True)
        return f"{name} has every picture and sound, so there is no prompt to write."
    text = prompts(name, content.setting.book, wanted)
    (folder / PROMPTS_FILE).write_text(text, encoding="utf-8", newline="\n")
    written = sum(ready(asset) for asset in wanted)
    said = f"Wrote worlds/{name}/{PROMPTS_FILE} with {written} prompts."
    if written < len(wanted):
        said += (
            f" {len(wanted) - written} more pictures and sounds have none yet, since their texts "
            "still say TO WRITE; the file names them."
        )
    return said


def _build(worlds: Path, name: str) -> str:
    write_client_file(worlds / name, open_world(worlds, name))
    return f"{name} can be played. Wrote worlds/{name}/{CLIENT_FILE.as_posix()}."


_COMMANDS: dict[str, Callable[[Path, str], str]] = {
    "new": _new,
    "check": _check,
    "prompts": _prompts,
    "build": _build,
}


def main(argv: Sequence[str] | None = None) -> int:
    words = list(sys.argv[1:] if argv is None else argv)
    try:
        # Refuses a variable the server would refuse too.
        worlds = get_settings().worlds_dir
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    if len(words) != 2 or words[0] not in _COMMANDS:
        print(f"{USAGE}\n\nWorlds: {', '.join(world_names(worlds)) or 'none yet'}", file=sys.stderr)
        return 2
    command, name = words
    try:
        print(_COMMANDS[command](worlds, name))
    except (NoSuchWorld, NameRefused, Stopped) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    setup_logging("INFO")
    raise SystemExit(main())
