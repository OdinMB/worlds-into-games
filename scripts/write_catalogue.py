"""Writes the catalogue the client ships with, `client/src/api/catalogue.json`: the server's
catalogue view of the shipped content (ADR-0049). The crew pick is drawn from it before the server
answers, and the static site's build has only `client/` and Node, so the file is committed. Run it
after any content change; `server/tests/test_catalogue_file.py` fails while the file is behind:

    server/venv/Scripts/python scripts/write_catalogue.py

For another setting, set `SETTING` to its folder's name, as for the server. The test then fails by
design: it holds the committed file to the shipped setting.
"""

import json
from pathlib import Path

from worlds_into_games.api.views import catalogue_view
from worlds_into_games.content.loader import load_content, setting_dir
from worlds_into_games.settings import get_settings

TARGET = Path(__file__).resolve().parents[1] / "client" / "src" / "api" / "catalogue.json"


def main() -> None:
    settings = get_settings()
    setting = settings.setting
    view = catalogue_view(load_content(setting_dir(settings.worlds_dir, setting)))
    text = json.dumps(view.model_dump(mode="json"), ensure_ascii=False, indent=2)
    TARGET.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote the setting {setting} to {TARGET}")


if __name__ == "__main__":
    main()
