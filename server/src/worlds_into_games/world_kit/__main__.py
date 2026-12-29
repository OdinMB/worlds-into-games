"""`python -m worlds_into_games.world_kit build <world>`: writes what the client reads of a world
(`world_kit.client_file`), once a run can be played in it. The world is a folder's name in the
folder of worlds, as for the server (`WORLDS_DIR`).

Exit codes: 0 done; 1 the world cannot be played, with everything that stands in the way on
stderr and its file left as it was; 2 arguments that cannot be used.
"""

import argparse
import sys
from collections.abc import Sequence

from worlds_into_games.content.loader import ContentError, setting_dir
from worlds_into_games.logging import setup_logging
from worlds_into_games.run.playable import playable_content
from worlds_into_games.settings import get_settings
from worlds_into_games.world_kit.client_file import write_client_file

__all__ = ["main"]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m worlds_into_games.world_kit")
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="write what the client reads of a world")
    build.add_argument("world", help="the world's folder in worlds/")
    name: str = parser.parse_args(argv).world
    try:
        # Refuses a SETTING or another variable the server would refuse too.
        worlds = get_settings().worlds_dir
        content = playable_content(worlds, name)
    except (ContentError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    print(f"Wrote {write_client_file(setting_dir(worlds, name), content)}")
    return 0


if __name__ == "__main__":
    setup_logging("INFO")
    raise SystemExit(main())
