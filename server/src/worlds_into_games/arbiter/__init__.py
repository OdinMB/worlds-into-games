"""Encounter resolution: prompt assembly, episode schema, validation and consequence caps.

The run engine (`worlds_into_games.run`) and the API import only what is exported here, never the
arbiter's modules' internals (ADR-0017).
"""

from worlds_into_games.arbiter.consequences import AppliedConsequence
from worlds_into_games.arbiter.corrections import INVENTIONS
from worlds_into_games.arbiter.encounter import Encounter, EncounterSetup, assemble_encounter
from worlds_into_games.arbiter.episode import Episode
from worlds_into_games.arbiter.live_episode import (
    LiveEpisode,
    ShownBeat,
    ShownPart,
    StepEnded,
    StepOpened,
    parts_of,
)
from worlds_into_games.arbiter.prompt import system_prompt
from worlds_into_games.arbiter.resolve import ArbiterFailure, Resolution, resolve_encounter
from worlds_into_games.arbiter.setup import (
    Beliefs,
    ForwardPick,
    Loadout,
    RolledParts,
    RosterEntry,
    find_setup_problems,
    hook_subjects,
)
from worlds_into_games.arbiter.worked_example import example_problems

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
