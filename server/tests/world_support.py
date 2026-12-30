"""The worlds the tests play beside Salt Caravan: the shipped heist, The Long Weekend, which shares
none of its words, and copies of a shipped world's texts under another name. A copy has no pictures
or sounds, which no server reads."""

import re
import shutil
from functools import cache
from pathlib import Path

from tests.run_support import shipped_content
from worlds_into_games.content.library import Content
from worlds_into_games.content.loader import DEFAULT_SETTING_DIR, load_content, setting_dir
from worlds_into_games.settings import DEFAULT_WORLDS_DIR

SALT_CARAVAN = shipped_content().setting.name
HEIST = "long_weekend"
HEIST_DIR = setting_dir(DEFAULT_WORLDS_DIR, HEIST)
# What no other world's player or judge may read; client/world/build.test.ts looks for the same.
SALT_CARAVANS_OWN = re.compile(r"caravan|camel|desert|salt|oas[ie]s", re.IGNORECASE)


@cache
def heist_content() -> Content:
    return load_content(HEIST_DIR)


def heist_five() -> tuple[str, ...]:
    """The first five of the heist's crew."""
    return tuple(heist_content().crew)[:5]


def put_texts(worlds: Path, name: str, source: Path = DEFAULT_SETTING_DIR) -> Path:
    """The texts of a shipped world as a world called `name` in the folder `worlds`."""
    texts_alone = shutil.ignore_patterns("pictures", "sounds")
    return Path(shutil.copytree(source, worlds / name, ignore=texts_alone))
