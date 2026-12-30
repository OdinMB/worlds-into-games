"""The client's half of a world, `generated/client.json` in its folder: the catalogue the crew pick
draws before the server answers, the game's own sentences, and the book's title, look and loops
(ADR-0060). The client's build has Node and no reader of YAML, so the file is written here, with
every default filled in, and committed. `client/src/world/world.ts` gives it its types."""

import json
import os
import time
from pathlib import Path
from typing import Any

from worlds_into_games.api.views import catalogue_view
from worlds_into_games.content.library import Content

__all__ = ["CLIENT_FILE", "client_file", "write_client_file"]

# In the world's folder.
CLIENT_FILE = Path("generated", "client.json")
# The book's fields for whoever draws and records the world; no player's page needs them.
_FOR_THE_MAKER = {"picture_style", "sound_style"}
_TRIES = 10


def client_file(content: Content) -> dict[str, Any]:
    """What the client reads of the world."""
    book, told = content.setting.book, content.setting.words
    shown = book.model_dump(mode="json", exclude={"words", *_FOR_THE_MAKER})
    return {
        "catalogue": catalogue_view(content).model_dump(mode="json"),
        "words": book.words.model_dump(mode="json"),
        # What the world calls them, the same words its judge is told.
        "kinds": {
            "rite": {"a": told.rite, "one": told.the_rite, "many": told.rites},
            "custom": {"a": told.custom, "one": told.the_custom, "many": told.customs},
        },
        "book": {**shown, "colours": book.palette},
    }


def write_client_file(folder: Path, content: Content) -> Path:
    """Write the file into the world's `folder`, in one step, so that a game being played from it
    never reads half a file and an interrupted write leaves the last good one; its path."""
    path = folder / CLIENT_FILE
    text = json.dumps(client_file(content), ensure_ascii=False, indent=2)
    path.parent.mkdir(exist_ok=True)
    temporary = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        temporary.write_text(text + "\n", encoding="utf-8", newline="\n")
        _replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return path


def _replace(temporary: Path, path: Path) -> None:
    """Put the one in place of the other. Windows refuses while another program has the file open,
    as a virus scanner has for a moment after each write."""
    for _ in range(_TRIES):
        try:
            os.replace(temporary, path)
            return
        except PermissionError:
            time.sleep(0.1)
    os.replace(temporary, path)
