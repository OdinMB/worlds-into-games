"""The composition root: an app built from its settings wires the run store to the database
DATABASE_URL names, or to the files in RUNS_DIR without one, the tellings to the stand-in ARBITER
names and the spend cap to RUN_SPEND_CAP_USD; it holds the world SETTING names, or the site's
(ADR-0064); a live arbiter
without its key refuses to start, naming the stand-ins (ADR-0025), and so does a setting that is
not there, too small or broken (ADR-0052); an app handed its parts runs on them."""

import json
import shutil
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path

import httpx
import pytest
import yaml
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.api_support import worlds_of
from tests.arbiter_support import FIXTURE
from tests.run_support import shipped_content
from tests.world_support import HEIST, HEIST_DIR, put_texts
from worlds_into_games.alerts.kinds import AlertKind
from worlds_into_games.alerts.owner import NO_ALERTS, Alerts, OwnerAlerts
from worlds_into_games.api import app as app_module
from worlds_into_games.api import tellings as tellings_module
from worlds_into_games.api.app import AppParts, check_arbiter_can_tell, create_app
from worlds_into_games.api.rehearsal import rehearsal
from worlds_into_games.api.stand_ins import ModelFor
from worlds_into_games.api.tellings import Tellings
from worlds_into_games.run.file_store import FileRunStore
from worlds_into_games.settings import ArbiterMode, load_settings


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


@dataclass
class Database:
    """What an app did with the database its settings name: what it asked the store for, and what
    happened in what order, and which alerts it counted."""

    asked: dict[str, object] = field(default_factory=dict)
    happened: list[str] = field(default_factory=list)
    counted: list[AlertKind] = field(default_factory=list)
    table_fails: bool = False


@pytest.fixture
def database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Database:
    """Stands where Postgres would, for the run store and for the owner's alerts; no alert has
    anything to push, so nothing is sent."""
    seen = Database()

    class DatabaseStore(FileRunStore):
        """Stands in for the Postgres store: opened and closed as it is, its runs in files."""

        pool = "the store's pool"

        def __init__(self, url: str, **options: object) -> None:
            super().__init__(tmp_path / "database")
            seen.asked.update(options, url=url)

        def __enter__(self) -> "DatabaseStore":
            seen.happened.append("opened")
            return self

        def __exit__(self, *error: object) -> None:
            seen.happened.append("closed")

    class Ledger:
        def __init__(self, pool: object) -> None:
            assert pool == DatabaseStore.pool

        def create_missing(self) -> None:
            if seen.table_fails:
                raise OSError("no right to create a table")

        def record(self, kind: AlertKind) -> None:
            seen.counted.append(kind)

        def clear(self, kind: AlertKind) -> None:
            pass

    class WatchedTellings(Tellings):
        async def close(self) -> None:
            await super().close()
            seen.happened.append("tellings stopped")

    class WatchedAlerts(OwnerAlerts):
        async def close(self) -> None:
            await super().close()
            seen.happened.append("alerts stopped")

    monkeypatch.setattr(app_module, "PostgresRunStore", DatabaseStore)
    monkeypatch.setattr(app_module, "AlertLedger", Ledger)
    monkeypatch.setattr(app_module, "Tellings", WatchedTellings)
    monkeypatch.setattr(app_module, "OwnerAlerts", WatchedAlerts)
    return seen


def test_an_app_given_a_database_keeps_its_runs_there_until_the_tellings_have_stopped(
    tmp_path: Path, database: Database
):
    happened, asked = database.happened, database.asked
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


# A live server that alerts its owner. The key is no key, and every telling here breaks before it
# asks a model for anything.
ALERTING = {
    "ENVIRONMENT": "production",
    "DATABASE_URL": "postgresql://db.invalid/runs",
    "OPENAI_API_KEY": "sk-test",
    "NTFY_TOPIC": "a-topic",
    "NTFY_URL": "https://ntfy.invalid",
}


@pytest.fixture
def broken_tellings(monkeypatch: pytest.MonkeyPatch) -> None:
    async def broken(*args: object, **kwargs: object) -> None:
        raise RuntimeError("a bug in telling")

    monkeypatch.setattr(tellings_module, "tell", broken)


def _fail_a_story_on(env: dict[str, str]) -> Alerts:
    """Start a run on an app with these settings and set out, which fails, then stop the app; the
    alerts it had."""
    app = create_app(load_settings(env))
    with TestClient(app) as client:
        run = client.post("/api/runs", json={"randomize": True}).json()
        walker = run["crew"][0]
        forward = [
            {"member": walker["member"], "stance": "lead", "carries_item": bool(walker["item"])}
        ]
        set_out = client.post(
            f"/api/runs/{run['id']}/set-out?position=0", json={"forward": forward}
        )
        assert set_out.status_code == 202, set_out.text
        assert "event: untold" in client.get(f"/api/runs/{run['id']}/telling").text
    return app.state.alerts


@pytest.mark.usefixtures("broken_tellings")
def test_in_production_the_owner_is_alerted_until_the_tellings_have_stopped(database: Database):
    _fail_a_story_on(ALERTING)
    assert database.counted == [AlertKind.stories_failing]
    assert database.happened == ["opened", "tellings stopped", "alerts stopped", "closed"]


@pytest.mark.usefixtures("broken_tellings")
@pytest.mark.parametrize(
    "changed",
    [
        pytest.param({"ENVIRONMENT": "development"}, id="development-with-the-owners-env"),
        pytest.param({"NTFY_TOPIC": ""}, id="production-without-a-topic"),
    ],
)
def test_nobody_is_alerted_outside_production_or_without_a_topic(
    database: Database, changed: dict[str, str]
):
    assert _fail_a_story_on({**ALERTING, **changed}) is NO_ALERTS
    assert database.counted == []


@pytest.mark.parametrize(("environment", "answer"), [("production", 404), ("development", 200)])
def test_the_pages_that_document_the_routes_are_for_development_only(
    environment: str, answer: int
):
    app = create_app(
        load_settings({**ALERTING, "ENVIRONMENT": environment}), configure_logging=False
    )
    client = TestClient(app)
    pages = ("/docs", "/redoc", "/openapi.json")
    assert {page: client.get(page).status_code for page in pages} == dict.fromkeys(pages, answer)
    assert client.get("/api/health").status_code == 200


@pytest.mark.usefixtures("broken_tellings")
def test_a_table_that_cannot_be_made_costs_the_alerts_and_not_the_game(database: Database):
    database.table_fails = True
    assert _fail_a_story_on(ALERTING) is NO_ALERTS


async def test_an_app_handed_its_parts_runs_on_them_without_building_its_own(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    def nothing_built(*args: object) -> None:
        raise AssertionError("an app handed its parts builds none of its own")

    monkeypatch.setattr(app_module, "stand_in_for", nothing_built)
    monkeypatch.setattr(app_module, "playable_content", nothing_built)
    monkeypatch.setattr(app_module, "setup_logging", nothing_built)
    worlds = worlds_of(shipped_content())
    store = FileRunStore(tmp_path / "runs")
    tellings = Tellings(store, worlds, partial(rehearsal, pause_s=0), retry_pauses=())
    settings = load_settings({"ARBITER": "rehearsal", "RUN_SPEND_CAP_USD": "0.05"})
    app = create_app(
        settings,
        parts=AppParts(worlds, store, tellings, seed=lambda: 41),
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
def worlds(tmp_path: Path) -> Path:
    """An empty folder of worlds in place of the shipped one."""
    folder = tmp_path / "worlds"
    folder.mkdir()
    return folder


def app_on(worlds: Path, setting: str = "") -> FastAPI:
    return create_app(
        load_settings(
            {
                "ARBITER": "rehearsal",
                "RUNS_DIR": str(worlds.parent / "runs"),
                "SETTING": setting,
                "WORLDS_DIR": str(worlds),
            }
        )
    )


def refusal_to_start(worlds: Path, setting: str = "") -> str:
    with pytest.raises(ValueError) as refused, TestClient(app_on(worlds, setting)):
        pass
    return str(refused.value)


@pytest.fixture
def site(worlds: Path) -> Path:
    """A folder of worlds whose site has two games, the heist first."""
    put_texts(worlds, HEIST, HEIST_DIR)
    put_texts(worlds, "caravan")
    games = [{"world": HEIST, "path": "/play/"}, {"world": "caravan", "path": "/caravan/"}]
    (worlds / "site.json").write_text(json.dumps(games), encoding="utf-8")
    return worlds


def test_a_server_told_no_world_holds_those_of_the_site_in_their_order(site: Path):
    app = app_on(site)
    with TestClient(app):
        assert list(app.state.worlds) == [HEIST, "caravan"]


def test_a_server_told_a_world_holds_that_one_alone_on_the_site_or_not(site: Path):
    put_texts(site, "a_strangers")
    for name in ("caravan", "a_strangers"):
        app = app_on(site, name)
        with TestClient(app):
            assert list(app.state.worlds) == [name]


def test_one_game_of_the_site_that_cannot_be_played_stops_the_start(site: Path):
    (site / "caravan" / "example.yaml").write_text("encounter: {}\nepisode: {}\n", encoding="utf-8")
    refused = refusal_to_start(site)
    assert "caravan" in refused and "example.yaml" in refused


def test_a_setting_without_a_folder_refuses_to_start_naming_those_there_are(worlds: Path):
    for name in ("ferry", "caravan"):
        (worlds / name).mkdir()
    refused = refusal_to_start(worlds, "fery")
    assert "SETTING" in refused
    assert "'fery'" in refused
    assert "caravan, ferry" in refused


def test_a_folder_of_worlds_that_is_not_there_refuses_to_start_naming_the_variable(worlds: Path):
    # An installed server cannot find the repository, so this is what a missing WORLDS_DIR shows.
    refused = refusal_to_start(worlds / "nowhere", "ferry")
    assert "WORLDS_DIR" in refused
    assert "nowhere" in refused


def test_a_setting_too_small_for_a_run_refuses_to_start_naming_all_it_lacks(worlds: Path):
    small = worlds / "small"
    shutil.copytree(FIXTURE, small)
    places = small / "resting_places.yaml"
    only_one = yaml.safe_load(places.read_text(encoding="utf-8"))[:1]
    places.write_text(yaml.safe_dump(only_one, sort_keys=False), encoding="utf-8")
    # Its example is broken as well, and is told of in the same refusal.
    (small / "example.yaml").write_text("encounter: {}\nepisode: {}\n", encoding="utf-8")
    refused = refusal_to_start(worlds, "small")
    for lack in ("8 challenges", "5 crew members", "2 resting places", "encounter.challenge"):
        assert lack in refused


def test_a_setting_whose_example_cannot_be_shown_refuses_to_start(worlds: Path):
    broken = put_texts(worlds, "broken")
    (broken / "example.yaml").write_text("encounter: {}\nepisode: {}\n", encoding="utf-8")
    refused = refusal_to_start(worlds, "broken")
    assert "example.yaml" in refused
    assert "encounter.challenge" in refused


def test_an_app_on_a_live_arbiter_without_a_key_refuses_to_start(tmp_path: Path):
    app = create_app(load_settings({"RUNS_DIR": str(tmp_path / "runs")}))
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"), TestClient(app):
        pass
