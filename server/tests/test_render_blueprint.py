"""Holds render.yaml to the settings loader, the env.example files and the deployment rules.

The checks follow the side-project-render skill's references/blueprint.md, numbered as there.
Check 11 covers the pool size. Checks 9 and 11 cover the canonical address, CORS origin and
client-IP hop count once those settings exist; none does yet.
"""

import json
import re
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml

from worlds_into_games.content.site import site_worlds
from worlds_into_games.settings import load_settings

ROOT = Path(__file__).resolve().parents[2]
BLUEPRINT = ROOT / "render.yaml"
SERVER_SRC = ROOT / "server" / "src" / "worlds_into_games"
CLIENT_SRC = ROOT / "client" / "src"

BACKEND = "worlds-into-games-api"
STATIC_SITE = "worlds-into-games"

# What the loader needs before it reads the rest: production, with an address of no real server
# and without a credential.
MINIMAL = {"ENVIRONMENT": "production", "DATABASE_URL": "postgresql://db.invalid/runs"}

# Settings the loader reads that the blueprint must not name, each with its reason.
NOT_IN_BLUEPRINT: dict[str, str] = {
    "ARBITER": "development only: production runs live by default and refuses the stand-ins",
    "RUNS_DIR": "development only: production keeps its runs in Postgres",
    "SETTING": "the site has the games worlds/site.json lists; whoever hosts one world alone sets "
    "it on both services, in the dashboard",
}

# Variables a library reads itself; the loader never sees them.
LIBRARY_VARIABLES = {
    "LANGSMITH_API_KEY": "langsmith (LangChain tracing)",
    "LANGSMITH_TRACING": "langsmith (LangChain tracing)",
    "LANGSMITH_PROJECT": "langsmith (LangChain tracing)",
}

# Render's build settings, which Render reads and the app does not.
RENDER_BUILD_SETTINGS = {"PYTHON_VERSION", "NODE_VERSION", "SKIP_INSTALL_DEPS"}

# The canonical-address and CORS allowed-origin settings, once they exist (check 9).
MUST_BE_SYNC_FALSE: set[str] = set()

# Fixed whole-number settings such as the client-IP hop count and pool size (check 11).
WHOLE_NUMBER_SETTINGS = {"DB_POOL_SIZE"}

# From SIGTERM to SIGKILL where a service sets none (render.com/docs/blueprint-spec, 2026-12-31).
RENDER_DEFAULT_SHUTDOWN_DELAY_SECONDS = 30

# Client VITE_ names read in source but deliberately left out of the static site.
CLIENT_NOT_IN_BLUEPRINT: dict[str, str] = {}

SECRET_LOOKING = re.compile(r"PASSWORD|SECRET|KEY|TOKEN|TOPIC|EMAIL|DATABASE_URL")
CREDENTIAL_URL = re.compile(r"://[^/\s:@]+:[^/\s@]+@")

SERVICE_KEYS = {
    "type", "name", "runtime", "plan", "region", "branch", "autoDeployTrigger", "rootDir",
    "buildCommand", "startCommand", "healthCheckPath", "numInstances",
    "maxShutdownDelaySeconds", "staticPublishPath", "routes", "envVars", "buildFilter",
    "preDeployCommand", "headers",
}
ENV_VAR_KEYS = {"key", "value", "sync"}
ROUTE_KEYS = {"type", "source", "destination"}


# ---------------------------------------------------------------------------
# Strict reader
# ---------------------------------------------------------------------------


def read_blueprint() -> dict[str, dict[str, Any]]:
    data = yaml.safe_load(BLUEPRINT.read_text(encoding="utf-8"))
    unknown_top = set(data) - {"services"}
    if unknown_top:
        raise ValueError(f"Unknown top-level keys in render.yaml: {sorted(unknown_top)}")
    services: dict[str, dict[str, Any]] = {}
    for service in data["services"]:
        unknown = set(service) - SERVICE_KEYS
        if unknown:
            raise ValueError(f"Unknown keys in service {service.get('name')}: {sorted(unknown)}")
        for entry in service.get("envVars", []):
            unknown_entry = set(entry) - ENV_VAR_KEYS
            if unknown_entry or "key" not in entry:
                raise ValueError(f"Unreadable envVars entry in {service['name']}: {entry}")
        for route in service.get("routes", []):
            if set(route) - ROUTE_KEYS:
                raise ValueError(f"Unknown keys in route of {service['name']}: {route}")
        if service["name"] in services:
            raise ValueError(f"Service {service['name']} appears twice")
        services[service["name"]] = service
    return services


def env_entries(service: Mapping[str, Any]) -> list[dict[str, Any]]:
    return list(service.get("envVars", []))


def env_names(service: Mapping[str, Any]) -> list[str]:
    return [entry["key"] for entry in env_entries(service)]


def env_value(service: Mapping[str, Any], name: str) -> Any:
    for entry in env_entries(service):
        if entry["key"] == name:
            return entry.get("value")
    raise KeyError(name)


class RecordingEnv(Mapping[str, str]):
    """Notes every name the loader asks for. Mapping's get() and `in` go through __getitem__."""

    def __init__(self, values: dict[str, str]) -> None:
        # Not `self.values`, which would hide Mapping's values().
        self._values = values
        self.seen: set[str] = set()

    def __getitem__(self, name: str) -> str:
        self.seen.add(name)
        return self._values[name]

    def __iter__(self) -> Iterator[str]:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)


def variables_the_app_reads() -> list[str]:
    env = RecordingEnv(dict(MINIMAL))
    load_settings(env)
    return sorted(env.seen)


def env_example_names(path: Path) -> set[str]:
    names: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^#?\s*([A-Z][A-Z0-9_]*)=", line.strip())
        if match:
            names.add(match.group(1))
    return names


def client_vite_names() -> set[str]:
    names: set[str] = set()
    for path in CLIENT_SRC.rglob("*"):
        if path.suffix in {".ts", ".tsx", ".js", ".jsx"}:
            names.update(re.findall(r"import\.meta\.env\.(VITE_[A-Z0-9_]+)", path.read_text()))
    return names


@pytest.fixture(scope="module")
def services() -> dict[str, dict[str, Any]]:
    return read_blueprint()


@pytest.fixture(scope="module")
def backend(services: dict[str, dict[str, Any]]) -> dict[str, Any]:
    return services[BACKEND]


@pytest.fixture(scope="module")
def static_site(services: dict[str, dict[str, Any]]) -> dict[str, Any]:
    return services[STATIC_SITE]


# ---------------------------------------------------------------------------
# Every service
# ---------------------------------------------------------------------------


def test_1_every_variable_has_a_value_or_sync_false(services):
    for service in services.values():
        for entry in env_entries(service):
            has_value = "value" in entry and str(entry["value"]).strip() != ""
            is_sync_false = entry.get("sync") is False
            assert has_value != is_sync_false, f"{service['name']}: {entry}"


def test_2_services_name_nothing_their_code_does_not_read(services, backend):
    read_by_app = set(variables_the_app_reads())
    for name in env_names(backend):
        assert name in read_by_app | RENDER_BUILD_SETTINGS | set(LIBRARY_VARIABLES), name
    for service in services.values():
        names = env_names(service)
        assert len(names) == len(set(names)), f"{service['name']} names a variable twice"


def test_3_no_url_with_credentials():
    assert not CREDENTIAL_URL.search(BLUEPRINT.read_text(encoding="utf-8"))


def test_4_no_database_in_the_blueprint(services):
    # The header comment may mention them; the parsed file must not hold them.
    assert "databases" not in yaml.safe_load(BLUEPRINT.read_text(encoding="utf-8"))
    for service in services.values():
        for entry in env_entries(service):
            assert "fromDatabase" not in entry and "generateValue" not in entry, entry["key"]


def test_5_runtimes_are_pinned_to_the_version_files(backend, static_site):
    python_version = (ROOT / ".python-version").read_text().strip()
    node_version = (ROOT / ".node-version").read_text().strip()
    assert re.fullmatch(r"\d+\.\d+\.\d+", str(env_value(backend, "PYTHON_VERSION")))
    assert str(env_value(backend, "PYTHON_VERSION")) == python_version
    assert re.fullmatch(r"\d+\.\d+\.\d+", str(env_value(static_site, "NODE_VERSION")))
    assert str(env_value(static_site, "NODE_VERSION")) == node_version


# ---------------------------------------------------------------------------
# The backend web service
# ---------------------------------------------------------------------------


def test_6_every_setting_the_loader_reads_is_named_or_excluded(backend):
    named = env_names(backend)
    missing = [n for n in variables_the_app_reads() if n not in named and n not in NOT_IN_BLUEPRINT]
    assert missing == []


def test_7_nothing_that_must_never_be_on_a_host(backend):
    for name in env_names(backend):
        assert name not in NOT_IN_BLUEPRINT, name
        assert not name.startswith("VITE_"), name
        assert not name.startswith("TEST_"), name


def test_8_secret_looking_variables_are_sync_false(backend):
    for entry in env_entries(backend):
        if SECRET_LOOKING.search(entry["key"]):
            assert entry.get("sync") is False and "value" not in entry, entry["key"]


def test_9_canonical_address_and_cors_origin_are_sync_false(backend):
    for entry in env_entries(backend):
        if entry["key"] in MUST_BE_SYNC_FALSE:
            assert entry.get("sync") is False, entry["key"]


def test_10_backend_service_fields(backend):
    assert backend["type"] == "web"
    assert backend["runtime"] == "python"
    assert backend["region"] == "frankfurt"
    assert backend["branch"] == "main"
    assert backend["healthCheckPath"] == "/api/health"
    assert backend["buildCommand"]
    assert backend["startCommand"]


def test_11_production_marker_and_whole_numbers(backend):
    assert env_value(backend, "ENVIRONMENT") == "production"
    for name in WHOLE_NUMBER_SETTINGS:
        assert re.fullmatch(r"\d+", str(env_value(backend, name))), name


def test_12_shutdown_delay_exceeds_the_graceful_shutdown_timeout(backend):
    match = re.search(r"--timeout-graceful-shutdown\s+(\d+)", backend["startCommand"])
    assert match, "startCommand sets no --timeout-graceful-shutdown"
    if backend["plan"] == "free":
        # Render refuses the whole blueprint when a free service sets it.
        assert "maxShutdownDelaySeconds" not in backend
    delay = backend.get("maxShutdownDelaySeconds", RENDER_DEFAULT_SHUTDOWN_DELAY_SECONDS)
    assert delay > int(match.group(1))


def test_13_only_the_loader_reads_the_environment():
    offenders = [
        path.relative_to(SERVER_SRC).as_posix()
        for path in SERVER_SRC.rglob("*.py")
        if path.name != "settings.py"
        and re.search(r"os\.environ|os\.getenv", path.read_text(encoding="utf-8"))
    ]
    assert offenders == []


# ---------------------------------------------------------------------------
# The static site
# ---------------------------------------------------------------------------


def test_14_static_site_fields(static_site):
    assert static_site["type"] == "web"
    assert static_site["runtime"] == "static"
    assert static_site["staticPublishPath"]
    assert static_site["branch"] == "main"
    for field in ("region", "startCommand", "healthCheckPath"):
        assert field not in static_site, field


def test_15_static_site_variables_are_public_fixed_values(static_site):
    for entry in env_entries(static_site):
        assert "value" in entry and entry.get("sync") is None, entry["key"]
        assert entry["key"].startswith("VITE_") or entry["key"] in RENDER_BUILD_SETTINGS
        assert not SECRET_LOOKING.search(entry["key"]), entry["key"]


def test_16_every_vite_variable_the_client_reads_is_named(static_site):
    named = set(env_names(static_site))
    missing = client_vite_names() - named - set(CLIENT_NOT_IN_BLUEPRINT)
    assert missing == set()


def test_17_rewrites_leaving_the_site_use_https(static_site):
    for route in static_site.get("routes", []):
        destination = route["destination"]
        if not destination.startswith("/"):
            assert destination.startswith("https://"), destination


def test_18_every_page_is_reached_with_and_without_its_slash(static_site):
    routes = static_site["routes"]
    rewrites = {r["source"]: r["destination"] for r in routes if r["type"] == "rewrite"}
    folders = {
        path.parent.name
        for path in (ROOT / "client").glob("*/index.html")
        if path.parent.name != "dist"
    }
    assert folders, "the client has no page of its own folder"
    for folder in folders:
        for source in (f"/{folder}", f"/{folder}/"):
            assert rewrites.get(source) == f"/{folder}/index.html", source
    # An unknown address is a 404, not a second overview.
    assert [r["source"] for r in routes if "*" in r["source"]] == ["/api/*"]


def test_25_every_game_of_the_site_is_reached_with_and_without_its_slash(static_site):
    routes = static_site["routes"]
    rewrites = {r["source"]: r["destination"] for r in routes if r["type"] == "rewrite"}
    for game in json.loads((ROOT / "worlds" / "site.json").read_text(encoding="utf-8")):
        path = game["path"]
        assert path.startswith("/") and path.endswith("/"), path
        for source in (path.removesuffix("/"), path):
            assert rewrites.get(source) == f"{path}index.html", source


def test_26_browsers_keep_only_the_files_named_by_their_content(static_site):
    # The first game's files stand in /assets/, a further one's in its own folder.
    games = json.loads((ROOT / "worlds" / "site.json").read_text(encoding="utf-8"))
    folders = ["/assets/*", *(f"{game['path']}assets/*" for game in games[1:])]
    kept = {"name": "Cache-Control", "value": "public, max-age=31536000, immutable"}
    assert static_site["headers"] == [{"path": folder, **kept} for folder in folders]


# ---------------------------------------------------------------------------
# The worlds, which both services read (ADR-0059)
# ---------------------------------------------------------------------------


def test_21_both_services_build_from_the_root_where_the_worlds_are(services):
    # Without a rootDir, commands and the publish path start at the repository's root.
    for service in services.values():
        assert "rootDir" not in service, service["name"]


def test_22_the_server_is_told_where_the_worlds_are(backend):
    worlds = ROOT / env_value(backend, "WORLDS_DIR")
    assert all((worlds / name).is_dir() for name in site_worlds(worlds))


def test_23_a_change_to_a_world_deploys_both_services_and_one_to_the_other_service_neither(
    backend, static_site
):
    assert backend["buildFilter"] == {"paths": ["server/**", "worlds/**"]}
    assert static_site["buildFilter"] == {"paths": ["client/**", "worlds/**"]}


def test_24_the_build_commands_name_files_that_are_there(backend, static_site):
    # Written for the root: a path left over from a rootDir would fail only on Render.
    # The lock file and nothing else: installing the package too would fetch its build tool, which
    # no lock file pins, so the server runs from its source folder.
    assert backend["buildCommand"] == "pip install -r server/requirements.txt"
    assert f"--app-dir {SERVER_SRC.parent.relative_to(ROOT).as_posix()} " in backend["startCommand"]
    assert "--prefix client run build" in static_site["buildCommand"]
    assert static_site["staticPublishPath"] == "client/dist"


# ---------------------------------------------------------------------------
# What the privacy page promises (client/privacy/index.html)
# ---------------------------------------------------------------------------


def test_19_no_encounter_is_traced(backend):
    assert env_value(backend, "LANGSMITH_TRACING") == "false"


def test_20_the_servers_log_holds_no_visitors_address(backend):
    # Without the flag, uvicorn writes the address Render's proxy passes on into its access log.
    assert "--no-proxy-headers" in backend["startCommand"].split()


# ---------------------------------------------------------------------------
# The variable templates
# ---------------------------------------------------------------------------


def test_server_env_example_lists_every_variable_and_no_secret_value():
    path = ROOT / "server" / "env.example"
    listed = env_example_names(path)
    expected = set(variables_the_app_reads()) | set(LIBRARY_VARIABLES)
    assert expected - listed == set()
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\s*#?\s*([A-Z][A-Z0-9_]*)=(.*)$", line)
        if match and SECRET_LOOKING.search(match.group(1)):
            assert match.group(2).strip() == "", match.group(1)


def test_client_env_example_lists_every_variable_the_client_reads():
    listed = env_example_names(ROOT / "client" / "env.example")
    assert client_vite_names() - listed == set()
