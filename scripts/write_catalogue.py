"""Writes the catalogue the client ships with, `client/src/api/catalogue.json`: the server's
catalogue view of the shipped content (ADR-0049). The crew pick is drawn from it before the server
answers, and the static site's build has only `client/` and Node, so the file is committed. Run it
after any content change; `server/tests/test_catalogue_file.py` fails while the file is behind:

    server/venv/Scripts/python scripts/write_catalogue.py
"""

import json
from pathlib import Path

from narrative_rogue.api.views import catalogue_view
from narrative_rogue.content.loader import DEFAULT_SETTING_DIR, load_content

TARGET = Path(__file__).resolve().parents[1] / "client" / "src" / "api" / "catalogue.json"


def main() -> None:
    view = catalogue_view(load_content(DEFAULT_SETTING_DIR))
    text = json.dumps(view.model_dump(mode="json"), ensure_ascii=False, indent=2)
    TARGET.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {TARGET}")


if __name__ == "__main__":
    main()
