"""Whether a run can be played in a world: `playable_content` gives its content, or refuses it with
everything that stands in the way, before a player could meet any of it (ADR-0052)."""

import shutil
from pathlib import Path

import pytest
import yaml

from tests.arbiter_support import FIXTURE
from worlds_into_games.content.loader import DEFAULT_SETTING_DIR, ContentError
from worlds_into_games.run.playable import playable_content

BROKEN_EXAMPLE = "encounter: {}\nepisode: {}\n"


def copied(tmp_path: Path, name: str, source: Path = DEFAULT_SETTING_DIR) -> Path:
    """A copy of a world among the worlds in `tmp_path`."""
    folder = tmp_path / name
    shutil.copytree(source, folder)
    return folder


def test_a_world_with_all_a_run_needs_is_playable(tmp_path: Path):
    copied(tmp_path, "whole")
    assert len(playable_content(tmp_path, "whole").challenges) == 8


def test_a_world_without_an_example_is_playable(tmp_path: Path):
    (copied(tmp_path, "bare") / "example.yaml").unlink()
    assert playable_content(tmp_path, "bare").setting.example is None


def test_a_world_that_cannot_be_read_is_refused_as_the_loader_refuses_it(tmp_path: Path):
    (copied(tmp_path, "broken") / "world.md").unlink()
    with pytest.raises(ContentError, match=r"world\.md"):
        playable_content(tmp_path, "broken")


def test_what_a_small_world_lacks_and_what_is_wrong_with_its_example_are_told_together(
    tmp_path: Path,
):
    small = copied(tmp_path, "small", FIXTURE)
    (small / "example.yaml").write_text(BROKEN_EXAMPLE, encoding="utf-8")
    with pytest.raises(ValueError) as refused:
        playable_content(tmp_path, "small")
    for reason in ("'small'", "8 challenges", "example.yaml encounter.challenge", "episode.turns"):
        assert reason in str(refused.value)


def test_an_example_naming_a_stance_the_world_lacks_is_refused_naming_it(tmp_path: Path):
    # As in a copied world whose stances were rewritten and whose example was forgotten: the
    # judge would be shown a stance no player can take.
    folder = copied(tmp_path, "forgotten")
    path = folder / "stances.yaml"
    stances = yaml.safe_load(path.read_text(encoding="utf-8"))
    (offer,) = [stance for stance in stances if stance["id"] == "offer"]
    offer["id"] = "bluff"
    path.write_text(yaml.safe_dump(stances, sort_keys=False), encoding="utf-8")
    with pytest.raises(ValueError, match=r"example\.yaml encounter\.forward\[\d\]\.stance.*offer"):
        playable_content(tmp_path, "forgotten")
