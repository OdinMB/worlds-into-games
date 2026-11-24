"""Encounter resolution: prompt assembly, episode schema, validation and consequence caps."""

from narrative_rogue.arbiter.encounter import EncounterSetup, assemble_encounter
from narrative_rogue.arbiter.resolve import ArbiterFailure, Resolution, resolve_encounter

__all__ = [
    "ArbiterFailure",
    "EncounterSetup",
    "Resolution",
    "assemble_encounter",
    "resolve_encounter",
]
