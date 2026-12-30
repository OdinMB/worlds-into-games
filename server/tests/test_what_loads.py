"""What a program loads before it is of use: the world tools start without the model libraries,
which take seconds and are paid at every save of a world's text; a live server loads them at its
start, not at its first player's story, and loads nothing of the bake-off."""

import json
import os
import subprocess
import sys
from pathlib import Path

from worlds_into_games.settings import DEFAULT_WORLDS_DIR

MODEL_LIBRARIES = ("langchain", "openai", "langsmith", "tiktoken")


def _loaded_after(tmp_path: Path, code: str, **env: str) -> set[str]:
    """The modules a fresh interpreter holds after running `code`."""
    said = tmp_path / "loaded.json"
    script = tmp_path / "script.py"
    script.write_text(
        f"{code}\n"
        "import json, pathlib, sys\n"
        f"pathlib.Path({str(said)!r}).write_text(json.dumps(sorted(sys.modules)))\n",
        encoding="utf-8",
    )
    done = subprocess.run(
        [sys.executable, "-B", str(script)],
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return set(json.loads(said.read_text(encoding="utf-8")))


def _of(loaded: set[str], *starts: str) -> list[str]:
    return sorted(name for name in loaded if name.startswith(starts))


def test_the_world_tools_load_no_model_library(tmp_path: Path):
    worlds = tmp_path / "worlds"
    worlds.mkdir()
    # Every command, so an import inside one is seen as well.
    loaded = _loaded_after(
        tmp_path,
        "from worlds_into_games.world_kit.__main__ import main\n"
        "for command in ('new', 'check', 'prompts', 'build'):\n"
        "    assert main([command, 'tide_runners']) == 0\n",
        WORLDS_DIR=str(worlds),
    )
    assert "worlds_into_games.world_kit.client_file" in loaded
    assert _of(loaded, *MODEL_LIBRARIES) == []


def test_a_live_server_has_the_model_library_once_started_and_nothing_of_the_bake_off(
    tmp_path: Path,
):
    # The key is no key, and nothing is told, so nothing is asked of a model.
    loaded = _loaded_after(
        tmp_path,
        "from fastapi.testclient import TestClient\n"
        "from worlds_into_games.api.app import app\n"
        "with TestClient(app) as client:\n"
        "    assert client.get('/api/health').status_code == 200\n",
        ARBITER="live",
        OPENAI_API_KEY="sk-test",
        DATABASE_URL="",
        RUNS_DIR=str(tmp_path / "runs"),
        SETTING="salt_caravan",
        WORLDS_DIR=str(DEFAULT_WORLDS_DIR),
    )
    assert "langchain_openai" in loaded
    assert _of(loaded, "worlds_into_games.evals") == []
