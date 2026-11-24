"""Shared builders for the arbiter tests: the fixture content, loaded once, setups on it, and
episodes as a model would send them.

The setups name fixture ids only. Each builder returns a fresh structure, so a test may change it
freely before turning it into an `EncounterSetup` or an `Episode`.
"""

import copy
from collections.abc import Sequence
from functools import cache
from pathlib import Path
from typing import Any

from narrative_rogue.arbiter.encounter import Encounter, EncounterSetup, assemble_encounter
from narrative_rogue.arbiter.episode import Episode
from narrative_rogue.content.loader import Content, load_content

FIXTURE = Path(__file__).parent / "fixtures" / "content"

# Setup data as an eval case would write it in YAML: untyped by nature.
SetupData = dict[str, Any]


@cache
def fixture_content() -> Content:
    return load_content(FIXTURE)


# The Singing Dune with every kind of piece in play. Rolled: the first asks, the first forbids
# (whistling, which Idris's work-song can cross) and the first third variant (the one with a
# vignette). Idris is weary and steps forward, so he arrives Spent; Nadira is weary in the back
# row. Hasna holds the wound the hook needs; Tariq carries a scar. The clue on asks is true, the
# clue on forbids-running is false, the rumour points at asks-silence (not rolled, so false), and
# the third slot was scouted.
_DUNE: SetupData = {
    "challenge": "singing-dune",
    "rolled": {
        "asks": "singing-dune-asks-a-voice",
        "forbids": "singing-dune-forbids-whistling",
        "third": "singing-dune-sings-for-the-buried",
    },
    "conditions": ["hot-wind", "deep-night"],
    "hook": "singing-dune-knows-sand-in-the-lungs",
    "hook_subject": "hasna",
    "roster": [
        {"member": "hasna", "wounds": ["sand-in-the-lungs"]},
        {"member": "idris", "weary": True},
        {"member": "nadira", "weary": True},
        {"member": "tariq", "scars": ["rope-hard-hands"]},
    ],
    "beliefs": {
        "clues": ["singing-dune-clue-hums-back", "singing-dune-clue-torn-sandal"],
        "rumours": ["singing-dune-rumour-shut-mouths"],
        "scouted": ["third"],
    },
    "loadout": {
        "forward": [
            {"member": "idris", "stance": "distract", "items": ["blue-bead", "iron-needle"]},
            {"member": "tariq", "stance": "lead", "items": ["salt-cake"]},
        ],
        "rite": "ask-leave-at-sunset",
        "customs": ["we-pour-the-first-water"],
    },
}

# The Broker of the White Pan, with the item hook: Nadira carries the brass scales it names.
_BROKER: SetupData = {
    "challenge": "salt-pan-broker",
    "rolled": {
        "asks": "salt-pan-broker-asks-full-measure",
        "forbids": "salt-pan-broker-forbids-touching-the-scales",
        "third": "salt-pan-broker-holds-nothing",
    },
    "hook": "salt-pan-broker-knows-its-scales",
    "hook_subject": "nadira",
    "roster": [
        {"member": "hasna"},
        {"member": "idris"},
        {"member": "nadira"},
        {"member": "tariq"},
    ],
    "loadout": {
        "forward": [
            {"member": "nadira", "stance": "bargain", "items": ["brass-scales"]},
            {"member": "hasna", "stance": "watch", "items": []},
        ],
        "customs": [],
    },
}


def dune_setup() -> SetupData:
    return copy.deepcopy(_DUNE)


def broker_setup() -> SetupData:
    return copy.deepcopy(_BROKER)


def forward(*members: str) -> list[dict[str, Any]]:
    """A loadout's forward list: the named members with the dune setup's stances and items for
    Idris and Tariq, and none for anyone else."""
    carried = {"idris": ["blue-bead", "iron-needle"], "tariq": ["salt-cake"]}
    return [
        {"member": member, "stance": "shield", "items": carried.get(member, [])}
        for member in members
    ]


def assemble(data: SetupData) -> Encounter:
    return assemble_encounter(fixture_content(), EncounterSetup.model_validate(data))


def dune_encounter(*members: str) -> Encounter:
    """The dune setup with the named members stepping forward (Idris and Tariq by default)."""
    data = dune_setup()
    if members:
        data["loadout"]["forward"] = forward(*members)
    return assemble(data)


# --- episodes, as JSON-shaped data ---------------------------------------------------------------

# Episode data as a model sends it: untyped until validated.
EpisodeData = dict[str, Any]


def wound(member: str, card: str = "cracked-hands") -> dict[str, Any]:
    return {"kind": "wound", "member": member, "card_or_item": card}


def item_lost(member: str, item: str) -> dict[str, Any]:
    return {"kind": "item-lost", "member": member, "card_or_item": item}


def liability(member: str, source: str, *, crosses_forbids: bool = True) -> dict[str, Any]:
    return {
        "member": member,
        "source": source,
        "crosses_forbids": crosses_forbids,
        "reason": "It fired.",
    }


def judged(
    outcome: str,
    *consequences: dict[str, Any],
    cause: tuple[str, str] | None = None,
) -> dict[str, Any]:
    """One turn of the judgement; `cause` is a (member, source) pair."""
    return {
        "outcome": outcome,
        "summary": f"A {outcome} turn.",
        "cause": {"member": cause[0], "source": cause[1]} if cause else None,
        "consequences": list(consequences),
    }


def beat(actor: str = "idris", line: str = "He hums the dune's note.") -> dict[str, Any]:
    return {
        "actor": actor,
        "action": "steps up",
        "target": None,
        "item": None,
        "lights": [],
        "line": line,
        "pictures": ["challenge.singing-dune.main"],
        "close_up": None,
    }


def episode_data(
    turns: Sequence[dict[str, Any]] = (),
    *,
    grade: str = "mixed",
    liabilities: Sequence[dict[str, Any]] = (),
    spent: Sequence[str] = (),
) -> EpisodeData:
    """An episode with the given judged turns (three mixed turns without harm by default), the
    items `spent` on the ask (none by default) and one plain beat per narrated turn."""
    judged_turns = list(turns) or [judged("mixed"), judged("mixed"), judged("mixed")]
    return {
        "judgement": {
            "pieces": [{"piece": "blue-bead", "effect": "helps", "reason": "It was offered."}],
            "spent_on_ask": list(spent),
            "fired_liabilities": list(liabilities),
            "turns": judged_turns,
            "grade": grade,
            "deciding": ["The bead was taken as a fair coin."],
        },
        "turns": [
            {"title": f"Turn {number}", "beats": [beat(line=f"Beat of turn {number}.")]}
            for number in range(1, len(judged_turns) + 1)
        ],
        "aftermath": {
            "epilogue": "The dune falls quiet behind them.",
            "picture": "challenge.singing-dune.main",
            "debrief": [{"member": "idris", "line": "It liked my humming."}],
        },
    }


def make_episode(
    turns: Sequence[dict[str, Any]] = (),
    *,
    grade: str = "mixed",
    liabilities: Sequence[dict[str, Any]] = (),
    spent: Sequence[str] = (),
) -> Episode:
    return Episode.model_validate(
        episode_data(turns, grade=grade, liabilities=liabilities, spent=spent)
    )
