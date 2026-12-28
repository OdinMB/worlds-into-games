"""The composition root: an app built from its settings wires the run store to the database
DATABASE_URL names, or to the files in RUNS_DIR without one, the tellings to the stand-in ARBITER
names and the spend cap to RUN_SPEND_CAP_USD; a live arbiter
without its key refuses to start, naming the stand-ins (ADR-0025), and so does a setting that is
not there, too small or broken (ADR-0052); an app handed its parts runs on them."""

import shutil
from functools import partial
from pathlib import Path

import httpx
import pytest
import yaml
from fastapi.testclient import TestClient

from narrative_rogue.api import app as app_module
from narrative_rogue.api.app import AppParts, check_arbiter_can_tell, create_app
from narrative_rogue.api.stand_ins import ModelFor, rehearsal
from narrative_rogue.api.tellings import Tellings
from narrative_rogue.content import loader
from narrative_rogue.content.loader import DEFAULT_SETTING_DIR
from narrative_rogue.run.file_store import FileRunStore
from narrative_rogue.settings import ArbiterMode, load_settings
from tests.arbiter_support import FIXTURE
from tests.run_support import shipped_content


def test_a_live_arbiter_without_a_key_refuses_to_start_and_names_the_stand_ins():
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY") as refused:
        check_arbiter_can_tell(load_settings({}))
    assert "ARBITER=haiku" in str(refused.value)
    assert "ARBITER=rehearsal" in str(refused.value)


@pytest.mark.parametrize(
    "env",
    [
        {"OPENAI_API_KEY": "sk-test"},
        {"ARBITER": "rehearsal"},
        {"ARBITER": "haiku"},
    ],
    ids=["live-with-key", "rehearsal", "haiku"],
)
def test_an_arbiter_that_can_tell_starts(env):
    check_arbiter_can_tell(load_settings(env))


def test_an_app_built_from_its_settings_keeps_runs_tells_and_caps_as_they_say(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    asked: list[ArbiterMode] = []

    def rehearsal_without_pauses(mode: ArbiterMode) -> ModelFor | None:
        asked.append(mode)
        return partial(rehearsal, pause_s=0)

    monkeypatch.setattr(app_module, "stand_in_for", rehearsal_without_pauses)
    runs = tmp_path / "runs"
    settings = load_settings(
        {"ARBITER": "rehearsal", "RUNS_DIR": str(runs), "RUN_SPEND_CAP_USD": "0.05"}
    )
    app = create_app(settings)
    with TestClient(app) as client:
        assert asked == ["rehearsal"]
        assert app.state.spend_cap == settings.run_spend_cap_usd
        started = client.post("/api/runs", json={"randomize": True})
        assert started.status_code == 201, started.text
        run = started.json()
        assert (runs / f"{run['id']}.json").is_file()
        walker = run["crew"][0]
        forward = [
            {"member": walker["member"], "stance": "lead", "carries_item": bool(walker["item"])}
        ]
        set_out = client.post(
            f"/api/runs/{run['id']}/set-out?position=0", json={"forward": forward}
        )
        assert set_out.status_code == 202, set_out.text
        telling = client.get(f"/api/runs/{run['id']}/telling")
        assert "event: told" in telling.text
        assert client.get(f"/api/runs/{run['id']}").json()["position"] == 1


def test_an_app_given_a_database_keeps_its_runs_there_until_the_tellings_have_stopped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    happened: list[str] = []
    asked: dict[str, object] = {}

    class DatabaseStore(FileRunStore):
        """Stands in for the Postgres store: opened and closed as it is, its runs in files."""

        def __init__(self, url: str, **options: object) -> None:
            super().__init__(tmp_path / "database")
            asked.update(options, url=url)

        def __enter__(self) -> "DatabaseStore":
            happened.append("opened")
            return self

        def __exit__(self, *error: object) -> None:
            happened.append("closed")

    class WatchedTellings(Tellings):
        async def close(self) -> None:
            await super().close()
            happened.append("tellings stopped")

    monkeypatch.setattr(app_module, "PostgresRunStore", DatabaseStore)
    monkeypatch.setattr(app_module, "Tellings", WatchedTellings)
    address = "postgresql://db.invalid/runs"
    app = create_app(
        load_settings(
            {
                "ARBITER": "rehearsal",
                "RUNS_DIR": str(tmp_path / "files"),
                "DATABASE_URL": address,
                "DB_SCHEMA": "caravan",
                "DB_POOL_SIZE": "2",
            }
        )
    )
    with TestClient(app) as client:
        assert happened == ["opened"]
        started = client.post("/api/runs", json={"randomize": True})
        assert started.status_code == 201, started.text
        assert (tmp_path / "database" / f"{started.json()['id']}.json").is_file()
    assert happened == ["opened", "tellings stopped", "closed"]
    assert not (tmp_path / "files").exists()
    assert (asked["url"], asked["schema"], asked["pool_size"]) == (address, "caravan", 2)
    assert asked["content_hash"] == shipped_content().content_hash()


async def test_an_app_handed_its_parts_runs_on_them_without_building_its_own(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    def nothing_built(*args: object) -> None:
        raise AssertionError("an app handed its parts builds none of its own")

    monkeypatch.setattr(app_module, "stand_in_for", nothing_built)
    monkeypatch.setattr(app_module, "load_content", nothing_built)
    monkeypatch.setattr(app_module, "setup_logging", nothing_built)
    content = shipped_content()
    store = FileRunStore(tmp_path / "runs", content_hash=content.content_hash())
    tellings = Tellings(store, content, partial(rehearsal, pause_s=0), retry_pauses=())
    settings = load_settings({"ARBITER": "rehearsal", "RUN_SPEND_CAP_USD": "0.05"})
    app = create_app(
        settings,
        parts=AppParts(content, store, tellings, seed=lambda: 41),
        configure_logging=False,
    )
    # No lifespan runs under httpx's ASGITransport: the parts and the cap are there already.
    assert app.state.spend_cap == 0.05
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            started = await client.post("/api/runs", json={"randomize": True})
        assert started.status_code == 201, started.text
        assert store.load(started.json()["id"]).seed == 41
    finally:
        await tellings.close()


@pytest.fixture
def settings_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An empty folder of settings in place of the shipped one."""
    folder = tmp_path / "data"
    folder.mkdir()
    monkeypatch.setattr(loader, "SETTINGS_DIR", folder)
    return folder


def refusal_to_start(setting: str, tmp_path: Path) -> str:
    app = create_app(
        load_settings(
            {"ARBITER": "rehearsal", "RUNS_DIR": str(tmp_path / "runs"), "SETTING": setting}
        )
    )
    with pytest.raises(ValueError) as refused, TestClient(app):
        pass
    return str(refused.value)


def test_a_setting_without_a_folder_refuses_to_start_naming_those_there_are(
    settings_folder: Path, tmp_path: Path
):
    for name in ("ferry", "caravan"):
        (settings_folder / name).mkdir()
    refused = refusal_to_start("fery", tmp_path)
    assert "SETTING" in refused
    assert "'fery'" in refused
    assert "caravan, ferry" in refused


def test_a_setting_too_small_for_a_run_refuses_to_start_naming_all_it_lacks(
    settings_folder: Path, tmp_path: Path
):
    small = settings_folder / "small"
    shutil.copytree(FIXTURE, small)
    places = small / "resting_places.yaml"
    only_one = yaml.safe_load(places.read_text(encoding="utf-8"))[:1]
    places.write_text(yaml.safe_dump(only_one, sort_keys=False), encoding="utf-8")
    refused = refusal_to_start("small", tmp_path)
    for lack in ("8 challenges", "5 crew members", "2 resting places"):
        assert lack in refused


def test_a_setting_whose_example_cannot_be_shown_refuses_to_start(
    settings_folder: Path, tmp_path: Path
):
    broken = settings_folder / "broken"
    shutil.copytree(DEFAULT_SETTING_DIR, broken)
    (broken / "example.yaml").write_text("encounter: {}\nepisode: {}\n", encoding="utf-8")
    refused = refusal_to_start("broken", tmp_path)
    assert "example.yaml" in refused
    assert "encounter.challenge" in refused


def test_an_app_on_a_live_arbiter_without_a_key_refuses_to_start(tmp_path: Path):
    app = create_app(load_settings({"RUNS_DIR": str(tmp_path / "runs")}))
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"), TestClient(app):
        pass
