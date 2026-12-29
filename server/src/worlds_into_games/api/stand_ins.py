"""The development stand-ins for the arbiter's model (ADR-0022), chosen by ARBITER.

- `live` has no stand-in: `resolve_encounter` builds GPT-6 Luna, which spends OpenAI tokens.
- `rehearsal` tells each encounter with `RehearsalArbiter`, the bake-off's keyless fake: a legal
  episode with placeholder prose, written in no time, at no cost, and streamed in chunks so the
  game's streaming path runs as it does live.
- `haiku` tells it with Claude Haiku through the Claude Code CLI on this machine
  (`engine.claude_cli`): real prose and judgement, on the machine's Claude Code login instead of
  OpenAI's key, unstreamed and slower. Haiku is not the arbiter, so its stories measure nothing.

The game's one import of `evals` is here: the fake's episode writer is the one the bake-off keeps
legal, and copying it would let the two drift.
"""

import asyncio
from collections.abc import AsyncIterator, Callable
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGenerationChunk

from worlds_into_games.arbiter import Encounter
from worlds_into_games.engine.claude_cli import ClaudeCliChatModel
from worlds_into_games.evals.fake_model import FakeArbiterChatModel
from worlds_into_games.evals.picks import PickKind, TurnExpectation
from worlds_into_games.settings import ArbiterMode

__all__ = ["ModelFor", "RehearsalArbiter", "stand_in_for"]

# The model that tells `encounter` on one attempt, given that attempt's seed.
ModelFor = Callable[[Encounter, str], BaseChatModel]

# Every turn of a rehearsal may end good, bad or with nothing; never grave, so a rehearsed road
# loses no one without a cause a reader of the placeholder prose could see.
_ANY_TURN = TurnExpectation.of((PickKind.good, PickKind.bad, PickKind.none), {})

_CHUNK_CHARACTERS = 40


class RehearsalArbiter(FakeArbiterChatModel):
    """The bake-off's fake arbiter, streaming its reply in chunks of about 40 characters with
    `pause_s` between them; the last chunk carries the reply's usage and finish, as a streamed
    OpenAI reply does, so token callbacks fire and the call's usage is recorded."""

    pause_s: float = 0.05
    # Set explicitly, as LangChain requires, for a call to stream.
    streaming: bool = False

    async def _astream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> AsyncIterator[ChatGenerationChunk]:
        whole = self._generate(messages, stop, **kwargs).generations[0].message
        text = str(whole.content)
        pieces = [text[i : i + _CHUNK_CHARACTERS] for i in range(0, len(text), _CHUNK_CHARACTERS)]
        for index, piece in enumerate(pieces):
            last = index == len(pieces) - 1
            chunk = ChatGenerationChunk(
                message=AIMessageChunk(
                    content=piece,
                    usage_metadata=getattr(whole, "usage_metadata", None) if last else None,
                    response_metadata=whole.response_metadata if last else {},
                )
            )
            # LangChain fires the token callbacks for each chunk yielded.
            yield chunk
            if self.pause_s and not last:
                await asyncio.sleep(self.pause_s)


def rehearsal(encounter: Encounter, seed: str, *, pause_s: float = 0.05) -> RehearsalArbiter:
    """A streaming rehearsal arbiter for one attempt at `encounter`."""
    return RehearsalArbiter(
        encounter=encounter,
        expect=(_ANY_TURN, _ANY_TURN, _ANY_TURN),
        seed=seed,
        pause_s=pause_s,
        streaming=True,
    )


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
            return rehearsal
        case "haiku":
            return haiku
