"""The client's half of a world, `generated/client.json` in its folder: the catalogue the crew pick
draws before the server answers, the game's own sentences, and the book's title, look and loops
(ADR-0060). The client's build has Node and no reader of YAML, so the file is written here, with
every default filled in, and committed. `client/src/world/world.ts` gives it its types."""

import json
from pathlib import Path
from typing import Any

from worlds_into_games.api.views import catalogue_view
from worlds_into_games.content.library import Content

__all__ = ["CLIENT_FILE", "client_file", "write_client_file"]

# In the world's folder.
CLIENT_FILE = Path("generated", "client.json")
# The book's fields for whoever draws and records the world; no player's page needs them.
_FOR_THE_MAKER = {"picture_style", "sound_style"}


def client_file(content: Content) -> dict[str, Any]:
    """What the client reads of the world."""
    book = content.setting.book
    return {
        "catalogue": catalogue_view(content).model_dump(mode="json"),
        "words": book.words.model_dump(mode="json"),
        "book": book.model_dump(mode="json", exclude={"words", *_FOR_THE_MAKER}),
    }


def write_client_file(folder: Path, content: Content) -> Path:
    """Write the file into the world's `folder`; its path."""
    path = folder / CLIENT_FILE
    text = json.dumps(client_file(content), ensure_ascii=False, indent=2)
    path.parent.mkdir(exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
    return path
