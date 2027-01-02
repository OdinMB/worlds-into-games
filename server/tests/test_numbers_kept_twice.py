"""Numbers that have to stand in two places, since neither can read the other: each copy is held to
the server's own here, so that changing one of them alone fails a test and names the other."""

import re
from pathlib import Path

import pytest

from worlds_into_games.arbiter.limits import TURNS
from worlds_into_games.arbiter.setup import MAX_FORWARD
from worlds_into_games.run.postgres_store import KEPT_DAYS, KEPT_UNPLAYED_DAYS
from worlds_into_games.run.state import CREW_SIZE
from worlds_into_games.run.threshold import MAX_CUSTOMS

REPOSITORY = Path(__file__).parents[2]
PRIVACY_PAGE = REPOSITORY / "client" / "privacy" / "index.html"
# The crew the player picks, before the server answers, and the crew the harness's bots pick.
CREW_PICKS = {
    REPOSITORY / "client" / "src" / "start" / "crewPick.ts": r"^export const CREW_SIZE = (\d+)$",
    REPOSITORY / "harness" / "bot.py": r"^CREW_SIZE = (\d+)$",
}


def test_the_privacy_page_says_how_long_a_run_is_kept():
    """It says so twice, in the text and in the list of what is kept how long."""
    page = PRIVACY_PAGE.read_text(encoding="utf-8")
    promised = re.findall(r"played (?:a run|them) for (\d+) days", page)
    assert [int(days) for days in promised] == [KEPT_DAYS] * 2, (
        f"{PRIVACY_PAGE} and KEPT_DAYS in run/postgres_store.py must say the same, in both "
        "places of the page; a change of it changes the page's date too"
    )
    unplayed = re.findall(r"first encounter[^.;]* after (\d+) day", page)
    assert [int(days) for days in unplayed] == [KEPT_UNPLAYED_DAYS] * 2, (
        f"{PRIVACY_PAGE} and KEPT_UNPLAYED_DAYS in run/postgres_store.py must say the same"
    )


def test_everyone_who_picks_a_crew_picks_as_many_as_the_server_asks_for():
    picked = {
        path.name: [int(size) for size in re.findall(line, path.read_text("utf-8"), re.MULTILINE)]
        for path, line in CREW_PICKS.items()
    }
    assert picked == {path.name: [CREW_SIZE] for path in CREW_PICKS}


@pytest.mark.parametrize(
    ("copy", "line", "number"),
    [
        ("harness/bot.py", "MAX_FORWARD", MAX_FORWARD),
        ("harness/bot.py", "MAX_CUSTOMS", MAX_CUSTOMS),
        ("client/src/challenge/loadout.ts", "export const MAX_FORWARD", MAX_FORWARD),
        ("client/src/challenge/loadout.ts", "export const MAX_CUSTOMS", MAX_CUSTOMS),
        ("client/src/book/route.ts", "export const STEPS", TURNS),
    ],
)
def test_the_harness_and_the_client_have_the_servers_limits(copy: str, line: str, number: int):
    text = (REPOSITORY / copy).read_text(encoding="utf-8")
    assert re.findall(rf"^{line} = (\d+)$", text, re.MULTILINE) == [str(number)]
