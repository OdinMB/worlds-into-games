"""The development stand-ins for the arbiter's model (ADR-0022), chosen by ARBITER.

- `live` has no stand-in: `resolve_encounter` builds GPT-6 Luna, which spends OpenAI tokens.
- `rehearsal` tells each encounter with the bake-off's keyless fake (`api.rehearsal`): a legal
  episode with placeholder prose, written in no time and at no cost.
- `haiku` tells it with Claude Haiku through the Claude Code CLI on this machine
  (`engine.claude_cli`): real prose and judgement, on the machine's Claude Code login instead of
  OpenAI's key, unstreamed and slower. Haiku is not the arbiter, so its stories measure nothing.
"""

from collections.abc import Callable

from langchain_core.language_models import BaseChatModel

from worlds_into_games.arbiter import Encounter
from worlds_into_games.engine.claude_cli import ClaudeCliChatModel
from worlds_into_games.settings import ArbiterMode

__all__ = ["ModelFor", "stand_in_for"]

# The model that tells `encounter` on one attempt, given that attempt's seed.
ModelFor = Callable[[Encounter, str], BaseChatModel]


def haiku(encounter: Encounter, seed: str) -> ClaudeCliChatModel:
    """Claude Haiku through the Claude Code CLI; it takes the encounter from the prompt."""
    return ClaudeCliChatModel()


def stand_in_for(mode: ArbiterMode) -> ModelFor | None:
    """What builds each attempt's model under `mode`: None for `live`, whose model
    `resolve_encounter` builds itself."""
    match mode:
        case "live":
            return None
        case "rehearsal":
            # Imported here, so that a live server loads nothing of the bake-off.
            from worlds_into_games.api.rehearsal import rehearsal

            return rehearsal
        case "haiku":
            return haiku
