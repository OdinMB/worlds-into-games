"""Another world needs no change to the engine (ADR-0052): the heist, chosen by its folder's name,
is judged, graded, repaired and played in its own words, and none of Salt Caravan's reach its judge
or its page. What a player reads on a whole road through it is test_api_worlds.py's.

What the pieces of a setting must be is the loader's to test (test_content_loader.py)."""

import json
import re
from collections.abc import Iterator
from functools import partial
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openai.lib._pydantic import to_strict_json_schema  # what the OpenAI SDK sends for a model

from tests.arbiter_support import beat, episode_data, staged_for
from tests.run_support import shipped_content
from tests.world_support import (
    HEIST,
    HEIST_DIR,
    SALT_CARAVANS_OWN,
    heist_content,
    heist_five,
)
from worlds_into_games.api import app as app_module
from worlds_into_games.api.app import create_app
from worlds_into_games.api.rehearsal import rehearsal
from worlds_into_games.arbiter import Encounter, assemble_encounter, system_prompt
from worlds_into_games.arbiter.enforce import enforce
from worlds_into_games.arbiter.episode import Episode, episode_form
from worlds_into_games.arbiter.prompt import prompt_version, render_encounter
from worlds_into_games.content.library import Content
from worlds_into_games.content.models import SLOT_NAMES, ReconEffect
from worlds_into_games.evals.grader_prompt import grader_system_prompt
from worlds_into_games.run.rest import RestRefused, TakeAction, take_action
from worlds_into_games.run.roll import new_run
from worlds_into_games.run.state import FaceUp, ForwardChoice, RestStop, RunState, SetOut
from worlds_into_games.run.store import StoreFull
from worlds_into_games.run.threshold import encounter_setup
from worlds_into_games.settings import Settings, load_settings
from worlds_into_games.world_kit.client_file import client_file


@pytest.fixture
def heist() -> Content:
    return heist_content()


def settings_on_the_heist(tmp_path: Path) -> Settings:
    """A rehearsal server's settings on the heist, its runs in a folder of the test's."""
    return load_settings(
        {"ARBITER": "rehearsal", "RUNS_DIR": str(tmp_path / "runs"), "SETTING": HEIST}
    )


def first_encounter(content: Content) -> Encounter:
    """The first threshold of a run on `content`, met by the second of the crew: Marcus."""
    run = new_run(content, seed=7, crew=heist_five())
    forward = ForwardChoice(member="marcus", stance="front", carries_item=True)
    return assemble_encounter(content, encounter_setup(run, content, SetOut(forward=(forward,))))


def test_the_judge_and_its_grader_are_told_the_heists_world_in_the_heists_words(heist: Content):
    setting = heist.setting
    for_people = (HEIST_DIR / "guidance.md").read_text(encoding="utf-8").partition("\n## ")[0]
    introduction = [line for line in for_people.splitlines() if line]
    assert len(introduction) > 5
    for prompt in (system_prompt(setting), grader_system_prompt(setting)):
        assert setting.world in prompt
        assert setting.guidance.judging in prompt
        assert setting.guidance.reach in prompt
        assert f"({setting.words.given})" in prompt
        assert [line for line in introduction if line in prompt] == []
    told = system_prompt(setting)
    assert setting.guidance.player in told
    assert setting.guidance.voice in told
    assert "`crew` for the outfit as a whole" in told
    assert "A heist crew meets a threshold." in grader_system_prompt(setting)


def test_none_of_salt_caravans_words_reach_the_heists_judge(heist: Content):
    """In no file of its world, and in no encounter as a run rolls it: what the engine adds."""
    texts = [
        file.read_text(encoding="utf-8")
        for file in HEIST_DIR.rglob("*")
        if file.suffix in (".md", ".yaml")
    ]
    assert len(texts) > 20
    texts += [system_prompt(heist.setting), grader_system_prompt(heist.setting)]
    met: set[str] = set()
    for seed in range(12):
        run = new_run(heist, seed=seed, crew=None)
        stances = list(heist.stances)
        forward = tuple(
            ForwardChoice(member=member.member, stance=stance, carries_item=True)
            for member, stance in zip(run.crew, stances, strict=False)
        )[:3]
        for index, threshold in enumerate(run.road):
            here = run.model_copy(update={"road": run.road[index:]})
            out = SetOut(forward=forward, rite=run.rites[0], customs=run.customs[:1])
            encounter = assemble_encounter(heist, encounter_setup(here, heist, out))
            texts.append(render_encounter(encounter))
            met.add(threshold.challenge)
    assert met == set(heist.challenges)
    assert {word for text in texts for word in SALT_CARAVANS_OWN.findall(text)} == set()


def test_the_heists_judge_reads_of_warm_ups_and_house_rules_and_never_of_rites_or_customs(
    heist: Content,
):
    run = new_run(heist, seed=7, crew=heist_five())
    forward = ForwardChoice(member="marcus", stance="front", carries_item=True)
    out = SetOut(forward=(forward,), rite=run.rites[0], customs=run.customs[:1])
    encounter = assemble_encounter(heist, encounter_setup(run, heist, out))
    form = to_strict_json_schema(episode_form(heist.setting.words))
    sent = [
        system_prompt(heist.setting),
        grader_system_prompt(heist.setting),
        render_encounter(encounter),
        json.dumps(form),
    ]
    for text in sent:
        assert "warm-up" in text
        assert re.search("house[ -]rule", text)
        # The ids keep their kind: `rite.own-up` names a picture, `custom.never-run` another.
        assert re.findall(r"\b(?:rite|custom)s?\b(?!\.)", text, re.IGNORECASE) == []
    assert SALT_CARAVANS_OWN.findall(sent[3]) == []
    assert "{" not in "".join(_descriptions(form))


def _descriptions(node: object) -> Iterator[str]:
    if isinstance(node, dict):
        if isinstance(node.get("description"), str):
            yield node["description"]
        for value in node.values():
            yield from _descriptions(value)
    elif isinstance(node, list):
        for value in node:
            yield from _descriptions(value)


def test_none_of_salt_caravans_words_are_in_what_the_heists_page_reads(heist: Content):
    assert SALT_CARAVANS_OWN.findall(json.dumps(client_file(shipped_content())))
    assert SALT_CARAVANS_OWN.findall(json.dumps(client_file(heist))) == []


def test_a_consequence_that_falls_on_the_crew_as_one_falls_on_the_outfit(heist: Content):
    listed = render_encounter(first_encounter(heist)).partition("<consequences>")[2]
    assert "Falls on: the outfit; its target is null." in listed


def test_a_beat_may_not_hand_its_actor_what_the_heists_list_names_and_nobody_carries(
    heist: Content,
):
    encounter = first_encounter(heist)
    actor = encounter.forward[0].id
    data = staged_for(episode_data(), encounter)
    page = {**beat(actor), "pictures": [encounter.main_plate]}
    data["turns"][0]["beats"] = [
        page,
        {**page, "action": "raises his crowbar"},
        # Salt Caravan's list has a dagger; the heist's does not.
        {**page, "action": "draws his dagger"},
    ]
    kept = enforce(Episode.model_validate(data), encounter).episode.turns[0].beats
    assert [each.action for each in kept] == ["steps up", "draws his dagger"]


def test_two_settings_loaded_side_by_side_keep_their_own_prompts_and_versions(heist: Content):
    shipped = shipped_content().setting
    before = (system_prompt(shipped), prompt_version(shipped))
    assert system_prompt(heist.setting) != before[0]
    assert prompt_version(heist.setting) != before[1]
    assert (system_prompt(shipped), prompt_version(shipped)) == before


def test_the_server_plays_the_heist(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(app_module, "stand_in_for", lambda mode: partial(rehearsal, pause_s=0))
    with TestClient(create_app(settings_on_the_heist(tmp_path))) as client:
        run = client.post("/api/runs", json={"crew": list(heist_five())}).json()
        forward = {"member": heist_five()[0], "stance": "front", "carries_item": True}
        out = {"forward": [forward]}
        address = f"/api/runs/{run['id']}"
        assert client.post(f"{address}/set-out?position=0", json=out).status_code == 202
        told = client.get(f"{address}/telling").text
        assert "event: told" in told
        assert "The van pulls out, and nobody says anything for a while." in told
        assert client.get(address).json()["position"] == 1
        behind = client.post(f"{address}/set-out?position=0", json=out)
        assert behind.status_code == 409
        assert behind.json()["detail"] == "the outfit has gone on from here"


def test_an_action_with_nothing_left_to_find_out_says_so_in_the_heists_words(heist: Content):
    place, recon = next(
        (place, action)
        for place in heist.resting_places.values()
        for action in place.actions
        if action.cost == 0 and isinstance(action.effect, ReconEffect)
    )
    run = new_run(heist, seed=7, crew=heist_five())
    everything = tuple(
        FaceUp(threshold=index, part=part, action="earlier")
        for index in range(len(run.road))
        for part in SLOT_NAMES
    )
    here = run.model_copy(update={"rest": RestStop(place=place.id), "face_up": everything})
    with pytest.raises(RestRefused) as refused:
        take_action(here, heist, TakeAction(action=recon.id))
    said = "nobody there knows any more than the crew do"
    assert refused.value.problems == (f"{recon.name}: {said}",)


def test_a_player_the_heist_has_no_room_for_reads_so_in_its_words(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    def full(state: RunState) -> None:
        raise StoreFull("no room")

    app = create_app(settings_on_the_heist(tmp_path))
    with TestClient(app) as client:
        monkeypatch.setattr(app.state.store, "save", full)
        turned_away = client.post("/api/runs", json={"randomize": True})
        assert turned_away.status_code == 503
        said = "Too many jobs are running this weekend. Try again another night."
        assert turned_away.json()["detail"] == said
