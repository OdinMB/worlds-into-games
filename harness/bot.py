"""The bot that plays: it sees only what the player sees (the catalogue and the run view the API
sends) and fills the starting pick and each Set out from it, in one of a few styles.

- random: anything the rules allow, drawn evenly.
- bold: as many forward as may go, each with their item, a rite and two customs.
- cautious: the freshest member alone with their item, no rite, no customs.
- mixed: each run plays one of the three, drawn by the run's seed.

The game's own rules are the authority: a Set out it refuses is recorded by the simulator, and
the bot then tries `fallback`, the plainest legal one.
"""

from __future__ import annotations

import random
from typing import Any

PLAYERS = ("random", "bold", "cautious")
STYLES = (*PLAYERS, "mixed")
CREW_SIZE = 5
MAX_FORWARD = 3
MAX_CUSTOMS = 2
_FRESHNESS = {"fresh": 0, "weary": 1, "wounded": 2}

View = dict[str, Any]


def player_for_run(style: str, rng: random.Random) -> str:
    return rng.choice(PLAYERS) if style == "mixed" else style


def starting_crew(catalogue: View, rng: random.Random) -> list[str]:
    return rng.sample([member["id"] for member in catalogue["crew"]], CREW_SIZE)


def _walking(run: View) -> list[View]:
    return [member for member in run["crew"] if member["status"] != "lost"]


def _ids(pieces: list[View]) -> list[str]:
    return [piece["id"] for piece in pieces]


def _forward(member: View, stance: str, carry: bool) -> View:
    return {"member": member["member"], "stance": stance,
            "carries_item": carry and member["item"] is not None}


def set_out(player: str, run: View, catalogue: View, rng: random.Random) -> View:
    walking = _walking(run)
    stances = _ids(catalogue["stances"])
    rites = _ids(catalogue["rites"])
    customs = _ids(catalogue["customs"])
    if player == "bold":
        chosen = rng.sample(walking, min(MAX_FORWARD, len(walking)))
        return {
            "forward": [_forward(m, rng.choice(stances), True) for m in chosen],
            "rite": rng.choice(rites) if rites else None,
            "customs": rng.sample(customs, min(MAX_CUSTOMS, len(customs))),
        }
    if player == "cautious":
        freshest = min(walking, key=lambda m: _FRESHNESS.get(m["status"], 3))
        return {"forward": [_forward(freshest, rng.choice(stances), True)], "rite": None,
                "customs": []}
    if player == "random":
        chosen = rng.sample(walking, rng.randint(1, min(MAX_FORWARD, len(walking))))
        return {
            "forward": [_forward(m, rng.choice(stances), rng.random() < 0.5) for m in chosen],
            "rite": rng.choice([None, *rites]),
            "customs": rng.sample(customs, rng.randint(0, min(MAX_CUSTOMS, len(customs)))),
        }
    raise ValueError(f"unknown player {player!r}")


def fallback(run: View, catalogue: View) -> View:
    """The plainest Set out: the first who walks, the first stance, nothing carried."""
    first = _walking(run)[0]
    return {"forward": [_forward(first, catalogue["stances"][0]["id"], False)], "rite": None,
            "customs": []}
