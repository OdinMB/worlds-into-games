"""Encounter resolution: prompt assembly, episode schema, validation and consequence caps.

The run engine (`worlds_into_games.run`) and the API import only what is exported here, never the
arbiter's modules' internals (ADR-0017).

What makes a model call (`_LOADED_ON_FIRST_USE`) is loaded when it is first asked for, since it
brings the model libraries, which take seconds: the world tools need only the rules, and run at
every save of a world's text. The server asks for it at its start, through `run.telling`; both are
held by `test_what_loads.py`.
"""

from importlib import import_module
from typing import TYPE_CHECKING, Any

from worlds_into_games.arbiter.consequences import AppliedConsequence
from worlds_into_games.arbiter.corrections import INVENTIONS
from worlds_into_games.arbiter.encounter import Encounter, EncounterSetup, assemble_encounter
from worlds_into_games.arbiter.episode import Episode
from worlds_into_games.arbiter.prompt import system_prompt
from worlds_into_games.arbiter.setup import (
    Beliefs,
    ForwardPick,
    Loadout,
    RolledParts,
    RosterEntry,
    find_setup_problems,
    hook_subjects,
)
from worlds_into_games.arbiter.shown_parts import (
    ShownBeat,
    ShownPart,
    StepEnded,
    StepOpened,
    parts_of,
)
from worlds_into_games.arbiter.worked_example import example_problems

if TYPE_CHECKING:
    from worlds_into_games.arbiter.live_episode import LiveEpisode
    from worlds_into_games.arbiter.resolve import ArbiterFailure, Resolution, resolve_encounter

__all__ = [
    "INVENTIONS",
    "AppliedConsequence",
    "ArbiterFailure",
    "Beliefs",
    "Encounter",
    "EncounterSetup",
    "Episode",
    "ForwardPick",
    "LiveEpisode",
    "Loadout",
    "Resolution",
    "RolledParts",
    "RosterEntry",
    "ShownBeat",
    "ShownPart",
    "StepEnded",
    "StepOpened",
    "assemble_encounter",
    "example_problems",
    "find_setup_problems",
    "hook_subjects",
    "parts_of",
    "resolve_encounter",
    "system_prompt",
]

# Each such name and its module; the same names as under TYPE_CHECKING above.
_LOADED_ON_FIRST_USE = {
    "ArbiterFailure": "resolve",
    "LiveEpisode": "live_episode",
    "Resolution": "resolve",
    "resolve_encounter": "resolve",
}


def __getattr__(name: str) -> Any:
    module = _LOADED_ON_FIRST_USE.get(name)
    if module is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return getattr(import_module(f"{__name__}.{module}"), name)
