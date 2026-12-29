"""A second world for the tests: a night ferry, whose own words (fixtures/night_ferry) stand over
the shipped people, places and things. It has no example, and nothing here has pictures or sounds,
which no server reads."""

import shutil
from pathlib import Path

from worlds_into_games.content.library import Content
from worlds_into_games.content.loader import DEFAULT_SETTING_DIR, load_content, setting_dir

FERRY = "night_ferry"
_OWN_WORDS = Path(__file__).parent / "fixtures" / FERRY


def put_shipped(worlds: Path, name: str) -> Path:
    """The texts of the shipped world as a world called `name` in the folder `worlds`."""
    texts_alone = shutil.ignore_patterns("pictures", "sounds")
    return Path(shutil.copytree(DEFAULT_SETTING_DIR, worlds / name, ignore=texts_alone))


def put_ferry(worlds: Path) -> Path:
    """The night ferry in the folder `worlds`."""
    folder = put_shipped(worlds, FERRY)
    (folder / "example.yaml").unlink()
    shutil.copytree(_OWN_WORDS, folder, dirs_exist_ok=True)
    return folder


def load_ferry(worlds: Path) -> Content:
    return load_content(setting_dir(worlds, FERRY))
