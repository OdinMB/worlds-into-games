"""What the client reads of each world, `worlds/<name>/generated/client.json`, is what the tool
would write from the world's files today (ADR-0060). The crew pick is drawn from it before the
server answers, so a file left behind would show the player other words than the run's."""

import json
import shutil
from pathlib import Path
from typing import get_args

import pytest

from tests.arbiter_support import FIXTURE
from worlds_into_games.api.views import catalogue_view
from worlds_into_games.content.book import LookName
from worlds_into_games.content.loader import DEFAULT_SETTING_DIR, load_content
from worlds_into_games.run.playable import playable_content
from worlds_into_games.settings import DEFAULT_WORLDS_DIR
from worlds_into_games.world_kit.__main__ import main
from worlds_into_games.world_kit.client_file import CLIENT_FILE, client_file, write_client_file

WORLDS = sorted(path.name for path in DEFAULT_WORLDS_DIR.iterdir() if path.is_dir())


@pytest.fixture
def worlds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A folder of worlds the tool works in, in place of the repository's."""
    monkeypatch.setenv("WORLDS_DIR", str(tmp_path))
    return tmp_path


@pytest.mark.parametrize("name", WORLDS)
def test_a_worlds_file_is_what_build_would_write_today(name: str, tmp_path: Path):
    folder = DEFAULT_WORLDS_DIR / name
    write_client_file(tmp_path, playable_content(DEFAULT_WORLDS_DIR, name))
    committed, today = folder / CLIENT_FILE, tmp_path / CLIENT_FILE
    rewrite = f"npm run world -- build {name}"
    assert committed.is_file(), f"write it with: {rewrite}"
    assert committed.read_bytes() == today.read_bytes(), f"it is behind; write it with: {rewrite}"


def test_the_file_holds_the_catalogue_the_words_and_the_book_with_its_defaults():
    content = load_content(FIXTURE)
    whole = client_file(content)
    assert whole["catalogue"] == catalogue_view(content).model_dump(mode="json")
    assert whole["words"] == content.setting.book.words.model_dump(mode="json")
    assert whole["book"]["title"] == content.setting.book.title
    assert whole["book"]["loops"]["road"] == {"seconds": None}


def test_the_styles_for_drawing_the_world_stay_out_of_the_players_file(tmp_path: Path):
    world = tmp_path / "world"
    shutil.copytree(FIXTURE, world)
    (world / "book.yaml").write_text("picture_style: In charcoal\n", encoding="utf-8")
    assert "charcoal" not in json.dumps(client_file(load_content(world)))


def test_the_file_names_the_look_and_holds_the_colours_it_brings(tmp_path: Path):
    world = tmp_path / "world"
    shutil.copytree(FIXTURE, world)
    (world / "book.yaml").write_text("look: poster\n", encoding="utf-8")
    content = load_content(world)
    book = client_file(content)["book"]
    assert (book["look"], book["colours"]) == ("poster", content.setting.book.palette)


def test_the_looks_a_world_may_name_are_those_the_client_has():
    looks = DEFAULT_WORLDS_DIR.parent / "client" / "src" / "looks"
    assert {path.name for path in looks.iterdir() if path.is_dir()} == set(get_args(LookName))


def test_build_writes_the_file_of_the_world_it_is_given(
    worlds: Path, capsys: pytest.CaptureFixture[str]
):
    shutil.copytree(DEFAULT_SETTING_DIR, worlds / "copy")
    shutil.rmtree(worlds / "copy" / "generated", ignore_errors=True)
    assert main(["build", "copy"]) == 0
    assert (worlds / "copy" / CLIENT_FILE).is_file()
    assert "copy" in capsys.readouterr().out


@pytest.mark.parametrize("missing", ["world.md", "challenges/noon-city.yaml"])
def test_build_leaves_the_file_as_it_was_for_a_world_that_cannot_be_played(
    worlds: Path, missing: str, capsys: pytest.CaptureFixture[str]
):
    shutil.copytree(DEFAULT_SETTING_DIR, worlds / "copy")
    (worlds / "copy" / missing).unlink()
    file = worlds / "copy" / CLIENT_FILE
    file.parent.mkdir(exist_ok=True)
    file.write_text("the last good one", encoding="utf-8")
    assert main(["build", "copy"]) == 1
    assert file.read_text(encoding="utf-8") == "the last good one"
    assert capsys.readouterr().err


def test_build_names_the_worlds_there_are_for_one_that_is_not(
    worlds: Path, capsys: pytest.CaptureFixture[str]
):
    (worlds / "ferry").mkdir()
    assert main(["build", "fery"]) == 1
    assert "ferry" in capsys.readouterr().err
