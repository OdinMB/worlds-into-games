"""The tools for whoever makes a world (`npm run world -- new|check|prompts <name>`): what `new`
writes plays a whole road at once, and `check` and `prompts` name exactly what is not there, for
someone who has never seen the code. `build` is test_client_files.py's."""

import re
import shutil
from functools import partial
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.api_support import paying, recons
from worlds_into_games.api import app as app_module
from worlds_into_games.api.app import create_app
from worlds_into_games.api.stand_ins import rehearsal
from worlds_into_games.content.book import BookWords
from worlds_into_games.content.loader import DEFAULT_SETTING_DIR, load_content
from worlds_into_games.content.site import site_worlds
from worlds_into_games.settings import DEFAULT_WORLDS_DIR, load_settings
from worlds_into_games.world_kit.__main__ import main
from worlds_into_games.world_kit.assets import assets
from worlds_into_games.world_kit.check import Report, report
from worlds_into_games.world_kit.client_file import CLIENT_FILE
from worlds_into_games.world_kit.on_disk import files_in
from worlds_into_games.world_kit.open_world import Stopped, open_world
from worlds_into_games.world_kit.prompts import PAPERS, PROMPTS_FILE

PNG = b"\x89PNG\r\n\x1a\n"


@pytest.fixture
def worlds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty folder of worlds the tools work in, in place of the repository's."""
    folder = tmp_path / "worlds"
    folder.mkdir()
    monkeypatch.setenv("WORLDS_DIR", str(folder))
    return folder


@pytest.fixture
def started(worlds: Path) -> Path:
    """The folder of a world as `new` leaves it."""
    assert main(["new", "tide_runners"]) == 0
    return worlds / "tide_runners"


@pytest.fixture
def copied(worlds: Path) -> Path:
    """Salt Caravan among the worlds, with every picture and sound."""
    return Path(shutil.copytree(DEFAULT_SETTING_DIR, worlds / "copy"))


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def of(world: Path) -> Report:
    return report(world.parent, world.name)


def why(world: Path, file: str) -> str:
    (found,) = [stray.why for stray in of(world).strays if stray.file == file]
    return found


# What a world can have


def test_salt_caravans_files_are_exactly_the_pictures_and_sounds_a_world_can_have():
    everything = assets(load_content(DEFAULT_SETTING_DIR))
    there = set(files_in(DEFAULT_SETTING_DIR))
    assert [asset.stem for asset in everything if there.isdisjoint(asset.files)] == []
    assert there - {file for asset in everything for file in asset.files} == set()


@pytest.mark.parametrize("name", site_worlds(DEFAULT_WORLDS_DIR))
def test_a_game_of_the_site_is_finished(name: str):
    """The gate for a game that goes online: no text, example, picture or sound is still to come."""
    finished = Report(
        name=name,
        unwritten=(),
        has_example=True,
        missing=(),
        strays=(),
        wrong_picture_ids=(),
    )
    assert report(DEFAULT_WORLDS_DIR, name) == finished


# new


def test_a_new_world_plays_a_whole_road_at_once(
    started: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(app_module, "stand_in_for", lambda mode: partial(rehearsal, pause_s=0))
    settings = load_settings(
        {
            "ARBITER": "rehearsal",
            "RUNS_DIR": str(tmp_path / "runs"),
            "SETTING": started.name,
            "WORLDS_DIR": str(started.parent),
        }
    )
    rested: list[str] = []
    with TestClient(create_app(settings)) as client:
        run = client.post("/api/runs", json={"randomize": True}).json()
        while run["end"] is None:
            address = f"/api/runs/{run['id']}"
            if run["rest"] is not None:
                rested.append(run["rest"]["place"])
                acted = client.post(f"{address}/rest/action", json=paying(recons(run)[0], run))
                assert acted.status_code == 200, acted.text
            member = next(one for one in run["crew"] if one["status"] != "lost")
            pick = {"member": member["member"], "stance": "lead", "carries_item": False}
            out = client.post(
                f"{address}/set-out?position={run['position']}", json={"forward": [pick]}
            )
            assert out.status_code == 202, out.text
            assert "event: told" in client.get(f"{address}/telling").text
            run = client.get(address).json()
    assert run["end"]["reason"] == "arrived"
    assert len(run["history"]) == 8
    assert len(rested) == 2


def test_a_new_worlds_file_for_the_page_is_there(started: Path):
    assert (started / CLIENT_FILE).is_file()


def test_every_text_of_a_new_world_is_reported_as_still_to_be_written(started: Path):
    marked = [
        line
        for path in started.rglob("*.*")
        if path.suffix in {".yaml", ".md"}
        for line in path.read_text(encoding="utf-8").splitlines()
        if "TO WRITE" in line and not line.lstrip().startswith("#")
    ]
    assert len(of(started).unwritten) == len(marked) > 0


def test_a_text_that_is_written_is_no_longer_reported(started: Path):
    before = of(started).unwritten
    edit(started / "crew.yaml", '"TO WRITE: member 1"', "Ada")
    after = of(started).unwritten
    (written,) = set(before) - set(after)
    assert (written.file, written.place.label) == ("crew.yaml", "member-1.name")


@pytest.mark.parametrize("name", ["Tide Runners", "../tide", "", "rehearsal", "haiku", "con"])
def test_new_refuses_a_name_no_world_can_have(
    worlds: Path, name: str, capsys: pytest.CaptureFixture[str]
):
    assert main(["new", name]) == 1
    assert list(worlds.iterdir()) == []
    assert capsys.readouterr().err


def test_new_leaves_a_world_that_is_there_as_it_is(
    started: Path, capsys: pytest.CaptureFixture[str]
):
    edit(started / "crew.yaml", '"TO WRITE: member 1"', "Ada")
    assert main(["new", started.name]) == 1
    assert "Ada" in (started / "crew.yaml").read_text(encoding="utf-8")
    assert started.name in capsys.readouterr().err


def test_every_line_of_a_new_book_can_be_put_to_use_as_the_file_says(started: Path):
    book = started / "book.yaml"
    text = book.read_text(encoding="utf-8")
    # A # alone, as the file calls it: before a key, or before a line indented under one.
    used = re.sub(r"^#(?=\S|  )", "", text, flags=re.MULTILINE)
    assert used != text
    book.write_text(used, encoding="utf-8")
    setting = open_world(started.parent, started.name).setting
    assert setting.book.host == "my-world.example.org"
    assert setting.book.source_url == "https://github.com/you/your-copy"
    assert setting.book.colours["umber"] == "#3a281e"
    assert setting.book.words == BookWords()


# check


def test_check_names_a_missing_and_a_misnamed_picture(copied: Path):
    crew = copied / "pictures" / "crew"
    (crew / "halima.webp").rename(crew / "halma.webp")
    assert [asset.file for asset in of(copied).missing] == ["pictures/crew/halima.webp"]
    assert "pictures/crew/halima.webp" in why(copied, "pictures/crew/halma.webp")


def test_a_name_in_the_wrong_case_is_told_even_where_the_disk_finds_it(copied: Path):
    share = copied / "pictures" / "share.jpg"
    share.rename(share.with_name("Share.JPG"))
    assert "pictures/share.jpg" in why(copied, "pictures/Share.JPG")


def test_a_picture_in_a_format_the_game_does_not_look_for_is_told(copied: Path):
    halima = copied / "pictures" / "crew" / "halima.webp"
    halima.rename(halima.with_suffix(".jpeg"))
    assert "halima.webp" in why(copied, "pictures/crew/halima.jpeg")


def test_a_picture_that_a_better_one_hides_is_told(copied: Path):
    (copied / "pictures" / "crew" / "halima.png").write_bytes(PNG)
    assert "halima.webp" in why(copied, "pictures/crew/halima.png")


def test_a_folder_named_like_a_text_stops_no_check(started: Path):
    (started / "old.yaml").mkdir()
    assert main(["check", started.name]) == 0


def test_an_icon_that_is_no_png_is_told(copied: Path):
    (copied / "pictures" / "icon.png").write_bytes(b"RIFF....WEBP")
    assert "PNG" in why(copied, "pictures/icon.png")


def test_a_picture_id_left_behind_by_a_new_id_is_told(started: Path):
    edit(started / "items.yaml", "- id: item-6", "- id: skeleton-key")
    for path in started.rglob("*.yaml"):
        text = path.read_text(encoding="utf-8")
        path.write_text(
            text.replace("item: item-6", "item: skeleton-key").replace(
                "[item-2, item-6]", "[item-2, skeleton-key]"
            ),
            encoding="utf-8",
        )
    (told,) = of(started).wrong_picture_ids
    assert "item.skeleton-key" in told and "item.item-6" in told


def test_a_world_that_only_lacks_something_can_be_played(started: Path):
    assert main(["check", started.name]) == 0


def test_check_says_where_a_mistake_is_and_ends_with_1(
    started: Path, capsys: pytest.CaptureFixture[str]
):
    path = started / "crew.yaml"
    edit(path, "starting_item: item-3", "starting_itm: item-3")
    lines = path.read_text(encoding="utf-8").splitlines()
    line = next(n for n, text in enumerate(lines, start=1) if "starting_itm" in text)
    assert main(["check", started.name]) == 1
    said = capsys.readouterr().err
    assert f"crew.yaml, line {line}, member-3.starting_itm" in said
    assert "member-3.starting_item: is missing" in said


def test_a_mistake_in_an_actions_effect_is_found_at_its_line(started: Path):
    path = started / "resting_places.yaml"
    edit(path, "        scope: one", "        scope: some")
    lines = path.read_text(encoding="utf-8").splitlines()
    line = next(n for n, text in enumerate(lines, start=1) if "        scope: some" in text)
    with pytest.raises(Stopped) as stopped:
        open_world(started.parent, started.name)
    (reason,) = stopped.value.reasons
    assert reason.startswith(f"resting_places.yaml, line {line}, ")


def test_an_id_used_twice_is_told_with_the_line_of_each(started: Path):
    path = started / "items.yaml"
    edit(path, "- id: item-2", "- id: item-1")
    lines = path.read_text(encoding="utf-8").splitlines()
    first, second = (n for n, text in enumerate(lines, start=1) if text == "- id: item-1")
    with pytest.raises(Stopped) as stopped:
        open_world(started.parent, started.name)
    told = stopped.value.reasons[0]
    assert told.startswith(f"items.yaml, line {second}, ") and f"items.yaml, line {first}, " in told


def test_what_a_file_lacks_is_told_at_what_it_is_missing_from(started: Path):
    edit(started / "resting_places.yaml", "        kind: trade\n", "")
    with pytest.raises(Stopped) as stopped:
        open_world(started.parent, started.name)
    (reason,) = stopped.value.reasons
    assert "place-1.actions.place-1-trade.effect: has no 'kind'" in reason


def test_a_world_too_small_for_a_road_is_told_what_it_lacks(started: Path):
    (started / "challenges" / "encounter-8.yaml").unlink()
    with pytest.raises(Stopped) as stopped:
        open_world(started.parent, started.name)
    (reason,) = stopped.value.reasons
    assert "8" in reason and "7" in reason


# prompts


def test_a_prompt_holds_the_pieces_description_and_the_worlds_own_style(copied: Path):
    (copied / "pictures" / "crew" / "halima.webp").unlink()
    edit(copied / "book.yaml", "  Layered paper theatre", "  In charcoal. Layered paper theatre")
    assert main(["prompts", copied.name]) == 0
    text = (copied / PROMPTS_FILE).read_text(encoding="utf-8")
    assert "In charcoal." in text
    assert "pictures/crew/halima.webp" in text
    assert load_content(copied).crew["halima"].picture.description in text
    assert "musa" not in text


def test_a_piece_nobody_has_described_yet_gets_no_prompt_but_is_named(started: Path):
    assert main(["prompts", started.name]) == 0
    text = (started / PROMPTS_FILE).read_text(encoding="utf-8")
    prompted, _, unready = text.partition("## No prompt yet")
    assert "pictures/crew/member-1.webp" in unready
    assert "TO WRITE" not in prompted
    assert "pictures/book/camp.webp" in prompted


def test_prompts_for_a_whole_world_leave_none_behind(copied: Path):
    (copied / PROMPTS_FILE).write_text("of an earlier day", encoding="utf-8")
    assert main(["prompts", copied.name]) == 0
    assert not (copied / PROMPTS_FILE).exists()


def test_the_style_of_a_world_that_names_none_has_the_books_own_colours():
    css = (DEFAULT_WORLDS_DIR.parent / "client" / "src" / "index.css").read_text(encoding="utf-8")
    palette = dict(re.findall(r"--color-(\w+): (#\w{6});", css))
    assert {name: palette[name] for name in PAPERS} == PAPERS


def test_a_poster_world_that_names_no_style_is_asked_for_a_poster_and_no_torn_paper(started: Path):
    edit(started / "book.yaml", "#look: poster", "look: poster")
    assert main(["prompts", started.name]) == 0
    text = (started / PROMPTS_FILE).read_text(encoding="utf-8")
    assert "handmade paper" not in text and "paper theatre" not in text
    assert open_world(started.parent, started.name).setting.book.palette["ochre"] in text


# the commands


@pytest.mark.parametrize("words", [[], ["check"], ["chek", "copy"], ["check", "copy", "more"]])
def test_an_unusable_command_shows_the_commands_and_the_worlds(
    copied: Path, words: list[str], capsys: pytest.CaptureFixture[str]
):
    assert main(words) == 2
    said = capsys.readouterr().err
    assert "npm run world -- check" in said and "copy" in said


@pytest.mark.parametrize("command", ["check", "prompts", "build"])
def test_a_world_that_is_not_there_is_told_with_those_that_are(
    copied: Path, command: str, capsys: pytest.CaptureFixture[str]
):
    assert main([command, "coppy"]) == 1
    assert "copy" in capsys.readouterr().err
    assert not (copied.parent / "coppy").exists()


def test_an_interrupted_write_leaves_the_last_good_file(
    started: Path, monkeypatch: pytest.MonkeyPatch
):
    file = started / CLIENT_FILE
    before = file.read_bytes()

    def no(*_: object) -> None:
        raise OSError("the disk is full")

    monkeypatch.setattr("worlds_into_games.world_kit.client_file.os.replace", no)
    with pytest.raises(OSError):
        main(["build", started.name])
    assert file.read_bytes() == before
    assert [path.name for path in file.parent.iterdir()] == [file.name]
