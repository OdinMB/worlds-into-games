"""Which games the site has (`worlds/site.json`): read in the order written, and refused, naming the
file, where it is missing or names none."""

from pathlib import Path

import pytest

from worlds_into_games.content.site import site_worlds
from worlds_into_games.settings import DEFAULT_WORLDS_DIR


def _site(worlds: Path, text: str) -> Path:
    (worlds / "site.json").write_text(text, encoding="utf-8")
    return worlds


def test_the_worlds_come_in_the_order_the_file_names_them(tmp_path: Path):
    games = '[{"world": "ferry", "path": "/ferry/"}, {"world": "caravan", "path": "/play/"}]'
    assert site_worlds(_site(tmp_path, games)) == ("ferry", "caravan")


def test_the_first_game_of_the_site_stays_salt_caravan():
    # A page opened before runs named their world starts one without naming any, and means it.
    assert site_worlds(DEFAULT_WORLDS_DIR)[0] == "salt_caravan"


def test_a_folder_without_the_file_is_refused_naming_both_variables(tmp_path: Path):
    # An installed server that is not told where the worlds are meets this one.
    for folder in (tmp_path, tmp_path / "nowhere"):
        with pytest.raises(ValueError, match="WORLDS_DIR.*SETTING") as refused:
            site_worlds(folder)
        assert "site.json" in str(refused.value)


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("[]", id="no-game"),
        pytest.param("[", id="no-json"),
        pytest.param('{"world": "ferry", "path": "/ferry/"}', id="no-list"),
        pytest.param('[{"path": "/ferry/"}]', id="no-world"),
        pytest.param('[{"world": "ferry"}]', id="no-path"),
        pytest.param('[{"world": "../ferry", "path": "/ferry/"}]', id="a-path-for-a-world"),
        pytest.param(
            '[{"world": "ferry", "path": "/a/"}, {"world": "ferry", "path": "/b/"}]', id="twice"
        ),
    ],
)
def test_a_file_that_names_no_games_is_refused(tmp_path: Path, text: str):
    with pytest.raises(ValueError, match=r"site\.json"):
        site_worlds(_site(tmp_path, text))
