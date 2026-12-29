"""Another world needs no change to the engine (ADR-0052): a night ferry, chosen by its folder's
name, is judged, graded, repaired and played in its own words, and none of Salt Caravan's reach a
prompt.

The ferry has a `world.md`, `guidance.md` and `setting.yaml` of its own (fixtures/night_ferry) over
the shipped people, places and things, and no example. What the pieces of a setting must be is the
loader's to test (test_content_loader.py)."""

import re
import shutil
from functools import partial
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.arbiter_support import beat, episode_data, staged_for
from tests.run_support import five, set_out, shipped_content
from worlds_into_games.api import app as app_module
from worlds_into_games.api.app import create_app
from worlds_into_games.api.stand_ins import rehearsal
from worlds_into_games.arbiter import Encounter, assemble_encounter, system_prompt
from worlds_into_games.arbiter.enforce import enforce
from worlds_into_games.arbiter.episode import Episode
from worlds_into_games.arbiter.prompt import prompt_version, render_encounter
from worlds_into_games.content.library import Content
from worlds_into_games.content.loader import DEFAULT_SETTING_DIR, load_content, setting_dir
from worlds_into_games.content.models import SLOT_NAMES, ReconEffect
from worlds_into_games.evals.grader_prompt import grader_system_prompt
from worlds_into_games.run.rest import RestRefused, TakeAction, take_action
from worlds_into_games.run.roll import new_run
from worlds_into_games.run.state import FaceUp, RestStop, RunState
from worlds_into_games.run.store import StoreFull
from worlds_into_games.run.threshold import encounter_setup
from worlds_into_games.settings import Settings, load_settings

FERRY = Path(__file__).parent / "fixtures" / "night_ferry"
SALT_CARAVANS_OWN = re.compile(r"caravan|salt|desert|camel|unseen", re.IGNORECASE)
# Words that stand only in the introduction of the ferry's guidance.md, which is for people.
INTRODUCTION = re.compile(r"heron|lighthouse|marmalade|second world", re.IGNORECASE)


@pytest.fixture
def worlds(tmp_path: Path) -> Path:
    """A folder of worlds that holds the night ferry, in place of the shipped one."""
    folder = tmp_path / "worlds"
    shutil.copytree(DEFAULT_SETTING_DIR, folder / "night_ferry")
    (folder / "night_ferry" / "example.yaml").unlink()
    shutil.copytree(FERRY, folder / "night_ferry", dirs_exist_ok=True)
    return folder


@pytest.fixture
def ferry(worlds: Path) -> Content:
    return load_content(setting_dir(worlds, "night_ferry"))


def settings_on(worlds: Path, tmp_path: Path) -> Settings:
    """A rehearsal server's settings on the ferry, its runs in a folder of the test's."""
    return load_settings(
        {
            "ARBITER": "rehearsal",
            "RUNS_DIR": str(tmp_path / "runs"),
            "SETTING": "night_ferry",
            "WORLDS_DIR": str(worlds),
        }
    )


def first_encounter(content: Content) -> Encounter:
    """The first threshold of a run on `content`, met by the first of the crew."""
    run = new_run(content, seed=7, crew=five())
    setup = encounter_setup(run, content, set_out(run.crew[0].member))
    return assemble_encounter(content, setup)


def test_the_judge_and_its_grader_are_told_the_ferrys_world_in_the_ferrys_words(ferry: Content):
    setting = ferry.setting
    for prompt in (system_prompt(setting), grader_system_prompt(setting)):
        assert setting.world in prompt
        assert setting.guidance.judging in prompt
        assert setting.guidance.reach in prompt
        assert f"({setting.words.given})" in prompt
        assert SALT_CARAVANS_OWN.findall(prompt) == []
        assert INTRODUCTION.findall(prompt) == []
    told = system_prompt(setting)
    assert setting.guidance.player in told
    assert setting.guidance.voice in told
    assert "`crew` for the ferry as a whole" in told
    assert "A night ferry's crew meets a threshold." in grader_system_prompt(setting)


def test_a_consequence_that_falls_on_the_crew_as_one_falls_on_the_ferry(ferry: Content):
    listed = render_encounter(first_encounter(ferry)).partition("<consequences>")[2]
    assert "Falls on: the ferry; its target is null." in listed
    assert "the caravan; its target" not in listed


def test_a_beat_may_not_hand_its_actor_what_the_ferrys_list_names_and_nobody_carries(
    ferry: Content,
):
    encounter = first_encounter(ferry)
    actor = encounter.forward[0].id
    data = staged_for(episode_data(), encounter)
    page = {**beat(actor), "pictures": [encounter.main_plate]}
    data["turns"][0]["beats"] = [
        page,
        {**page, "action": "raises his oar"},
        # The shipped setting's list has a dagger; the ferry's does not.
        {**page, "action": "draws his dagger"},
    ]
    kept = enforce(Episode.model_validate(data), encounter).episode.turns[0].beats
    assert [each.action for each in kept] == ["steps up", "draws his dagger"]


def test_two_settings_loaded_side_by_side_keep_their_own_prompts_and_versions(ferry: Content):
    shipped = shipped_content().setting
    before = (system_prompt(shipped), prompt_version(shipped))
    assert system_prompt(ferry.setting) != before[0]
    assert prompt_version(ferry.setting) != before[1]
    assert (system_prompt(shipped), prompt_version(shipped)) == before


def test_the_server_plays_the_ferry(
    worlds: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(app_module, "stand_in_for", lambda mode: partial(rehearsal, pause_s=0))
    with TestClient(create_app(settings_on(worlds, tmp_path))) as client:
        run = client.post("/api/runs", json={"crew": list(five())}).json()
        out = {"forward": [{"member": five()[0], "stance": "lead", "carries_item": True}]}
        address = f"/api/runs/{run['id']}"
        assert client.post(f"{address}/set-out?position=0", json=out).status_code == 202
        told = client.get(f"{address}/telling").text
        assert "event: told" in told
        assert "The ferry pushes on into the fog." in told
        assert client.get(address).json()["position"] == 1
        behind = client.post(f"{address}/set-out?position=0", json=out)
        assert behind.status_code == 409
        assert behind.json()["detail"] == "the ferry has gone on from here"


def test_an_action_with_nothing_left_to_find_out_says_so_in_the_ferrys_words(ferry: Content):
    place, recon = next(
        (place, action)
        for place in ferry.resting_places.values()
        for action in place.actions
        if action.cost == 0 and isinstance(action.effect, ReconEffect)
    )
    run = new_run(ferry, seed=7, crew=five())
    everything = tuple(
        FaceUp(threshold=index, part=part, action="earlier")
        for index in range(len(run.road))
        for part in SLOT_NAMES
    )
    here = run.model_copy(update={"rest": RestStop(place=place.id), "face_up": everything})
    with pytest.raises(RestRefused) as refused:
        take_action(here, ferry, TakeAction(action=recon.id))
    assert refused.value.problems == (f"{recon.name}: the far bank keeps the rest to itself",)


def test_a_player_the_ferry_has_no_room_for_reads_so_in_its_words(
    worlds: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    def full(state: RunState) -> None:
        raise StoreFull("no room")

    app = create_app(settings_on(worlds, tmp_path))
    with TestClient(app) as client:
        monkeypatch.setattr(app.state.store, "save", full)
        turned_away = client.post("/api/runs", json={"randomize": True})
        assert turned_away.status_code == 503
        assert turned_away.json()["detail"] == "Every berth is taken. Come back another night."
