"""Encounter resolution: prompt assembly, episode schema, validation and consequence caps.

The run engine (`narrative_rogue.run`) and the API import only what is exported here, never the
arbiter's modules' internals (ADR-0017).
"""

from narrative_rogue.arbiter.consequences import AppliedConsequence
from narrative_rogue.arbiter.corrections import INVENTIONS
from narrative_rogue.arbiter.encounter import Encounter, EncounterSetup, assemble_encounter
from narrative_rogue.arbiter.episode import Episode
from narrative_rogue.arbiter.live_episode import (
    LiveEpisode,
    ShownBeat,
    ShownPart,
    StepEnded,
    StepOpened,
    parts_of,
)
from narrative_rogue.arbiter.prompt import system_prompt
from narrative_rogue.arbiter.resolve import ArbiterFailure, Resolution, resolve_encounter
from narrative_rogue.arbiter.setup import (
    Beliefs,
    ForwardPick,
    Loadout,
    RolledParts,
    RosterEntry,
    find_setup_problems,
    hook_subjects,
)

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
    "find_setup_problems",
    "hook_subjects",
    "parts_of",
    "resolve_encounter",
    "system_prompt",
]
