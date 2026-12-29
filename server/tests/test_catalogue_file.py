"""The catalogue the client ships with, `client/src/api/catalogue.json`, is the server's catalogue
view of the shipped content: the crew pick is drawn from the file before the server answers, so a
content change that leaves the file behind would show the player other words than the run's."""

import json
from pathlib import Path

from tests.run_support import shipped_content
from worlds_into_games.api.views import catalogue_view

CATALOGUE_FILE = Path(__file__).resolve().parents[2] / "client" / "src" / "api" / "catalogue.json"
REWRITE = "server/venv/Scripts/python scripts/write_catalogue.py"


def test_the_clients_catalogue_file_is_the_catalogue_of_the_shipped_content():
    assert CATALOGUE_FILE.is_file(), f"write it with: {REWRITE}"
    shipped = json.loads(CATALOGUE_FILE.read_text(encoding="utf-8"))
    current = catalogue_view(shipped_content()).model_dump(mode="json")
    assert shipped == current, f"the content has changed; write the file again with: {REWRITE}"
