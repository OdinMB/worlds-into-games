"""A keyless stand-in chat model for dry runs and tests: answers the arbiter's call, and the
bake-off grader's, the way the real integrations do, so the dry run goes through
`generate_structured`, cost tracking and failure handling exactly as a paid run does.

`with_structured_output(schema, include_raw=True)` gives `{"raw", "parsed", "parsing_error"}`.
The raw `AIMessage` carries the JSON text as content, `usage_metadata` under the model name
`fake-arbiter` (input tokens estimated from the prompt's length, output tokens from the reply's),
and `response_metadata` with `finish_reason` and `normalized_finish_reason` in the Responses API's
shape. A `fault`, set by tests only, makes the reply one of the shapes the server must handle.
"""

import json
import random
from collections.abc import Callable
from typing import Any, Literal, Self

from langchain_core.exceptions import ModelRefusalError
from langchain_core.language_models import BaseChatModel, LanguageModelInput
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.messages.ai import UsageMetadata
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import BaseModel, ValidationError, model_validator

from narrative_rogue.arbiter.encounter import Encounter
from narrative_rogue.arbiter.episode import Episode, Grade
from narrative_rogue.evals.cost import estimate_tokens
from narrative_rogue.evals.fake_episode import (
    with_harm_over_budget,
    with_invented_actor,
    write_episode,
)
from narrative_rogue.evals.grader_schema import GraderVerdict

__all__ = ["FAKE_MODEL_NAME", "FakeArbiterChatModel", "Fault"]

# The name the fake's usage is tracked and priced under (unpriced unless a test prices it).
FAKE_MODEL_NAME = "fake-arbiter"

Fault = Literal["refusal", "unparseable", "truncated", "invented_id", "over_budget"]

_COMPLETED: dict[str, Any] = {"finish_reason": "completed", "normalized_finish_reason": "stop"}
_REFUSED: dict[str, Any] = {"finish_reason": "completed", "normalized_finish_reason": "refusal"}
_CUT_OFF: dict[str, Any] = {
    "finish_reason": "incomplete",
    "incomplete_details": {"reason": "max_output_tokens"},
    "normalized_finish_reason": "length",
}
_REFUSAL_TEXT = "I can't help with that."


def _text(content: str | list[str | dict[str, Any]]) -> str:
    if isinstance(content, str):
        return content
    return "".join(
        block if isinstance(block, str) else str(block.get("text") or "") for block in content
    )


class FakeArbiterChatModel(BaseChatModel):
    """Answers one call for `encounter`: for the `Episode` schema, a legal episode graded inside
    `band` (low, high), the same one for the same `seed`; as the bake-off's grader, for the
    `GraderVerdict` schema, the `judged_grade` of the episode it was shown, called fair."""

    encounter: Encounter
    band: tuple[Grade, Grade]
    seed: int | str = 0
    fault: Fault | None = None
    # The grade of the episode a grader call judges; without it the fake cannot grade.
    judged_grade: Grade | None = None
    model_name: str = FAKE_MODEL_NAME
    # The schema `with_structured_output` bound; a plain call has none.
    reply_schema: type[BaseModel] | None = None

    @model_validator(mode="after")
    def _band_runs_low_to_high(self) -> Self:
        low, high = self.band
        if low.ordinal > high.ordinal:
            raise ValueError(f"the band must run from low to high, not {low} to {high}")
        return self

    @property
    def _llm_type(self) -> str:
        return FAKE_MODEL_NAME

    def with_structured_output(
        self,
        schema: dict[str, Any] | type,
        *,
        include_raw: bool = False,
        **kwargs: Any,
    ) -> Runnable[LanguageModelInput, dict[str, Any] | BaseModel]:
        if not isinstance(schema, type) or not issubclass(schema, BaseModel):
            raise ValueError(f"{type(self).__name__} writes Pydantic schemas only, not {schema!r}")
        bound_schema: type[BaseModel] = schema
        if self._writer(bound_schema) is None:
            raise ValueError(f"{type(self).__name__} cannot write {bound_schema.__name__}")
        bound = self.model_copy(update={"reply_schema": bound_schema})

        def parse(raw: BaseMessage) -> dict[str, Any] | BaseModel:
            parsed, error = _parsed(raw, bound_schema)
            if include_raw:
                return {"raw": raw, "parsed": parsed, "parsing_error": error}
            if error is not None:
                raise error
            assert parsed is not None
            return parsed

        return bound | RunnableLambda(parse)

    # --- the reply --------------------------------------------------------------------------------

    def _writer(self, schema: type[BaseModel]) -> Callable[[], str] | None:
        """What writes the reply's JSON for `schema`, or None if the fake cannot."""
        if schema is Episode:
            return self._episode_json
        if schema is GraderVerdict and self.judged_grade is not None:
            return self._verdict_json
        return None

    def _verdict_json(self) -> str:
        """As the grader: the judged episode's own grade, called fair."""
        assert self.judged_grade is not None
        return GraderVerdict(
            grade=self.judged_grade, fair=True, why="The fake grader agrees with the arbiter."
        ).model_dump_json()

    def _episode_json(self) -> str:
        episode = write_episode(self.encounter, self.band, random.Random(self.seed))
        match self.fault:
            case "invented_id":
                episode = with_invented_actor(episode, self.encounter)
            case "over_budget":
                episode = with_harm_over_budget(episode, self.encounter)
            case "unparseable":
                # Complete JSON that misses a required part, so it cannot validate.
                data = episode.model_dump(mode="json")
                return json.dumps({key: value for key, value in data.items() if key != "turns"})
            case "refusal" | "truncated" | None:
                pass
        return episode.model_dump_json()

    def _reply(self) -> tuple[str, dict[str, Any]]:
        """The reply's text and its response metadata."""
        if self.fault == "refusal":
            return _REFUSAL_TEXT, _REFUSED
        writer = self._writer(self.reply_schema) if self.reply_schema else None
        if writer is None:
            raise ValueError(f"{type(self).__name__} answers only through with_structured_output")
        text = writer()
        if self.fault == "truncated":
            return text[: len(text) // 2], _CUT_OFF
        return text, _COMPLETED

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        prompt = "".join(_text(message.content) for message in messages)
        text, metadata = self._reply()
        input_tokens, output_tokens = estimate_tokens(prompt), estimate_tokens(text)
        message = AIMessage(
            content=text,
            usage_metadata=UsageMetadata(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens,
            ),
            response_metadata={"model_name": self.model_name, **metadata},
        )
        return ChatResult(generations=[ChatGeneration(message=message)])

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        # No I/O, so no executor thread: answer on the event loop.
        return self._generate(messages, stop, **kwargs)


def _parsed(raw: BaseMessage, schema: type[BaseModel]) -> tuple[BaseModel | None, Exception | None]:
    """The raw reply parsed into `schema`, or the error the real integrations report instead."""
    if raw.response_metadata.get("normalized_finish_reason") == "refusal":
        return None, ModelRefusalError(raw_message=raw)
    try:
        return schema.model_validate_json(_text(raw.content)), None
    except ValidationError as error:
        return None, error
