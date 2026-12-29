from collections.abc import AsyncIterator
from typing import Any

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessageChunk, BaseMessage
from langchain_core.outputs import ChatGenerationChunk, ChatResult

from worlds_into_games.engine.streaming import StreamTimer

Content = str | list[str | dict[str, Any]]


class FakeClock:
    def __init__(self, now: float = 0.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


class ScriptedStreamModel(BaseChatModel):
    """Streams scripted (time, content) chunks, setting the clock to each chunk's time before
    langchain hands the chunk to the callbacks."""

    clock: FakeClock
    script: list[tuple[float, Content]]
    streaming: bool = False

    @property
    def _llm_type(self) -> str:
        return "scripted-stream"

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        raise AssertionError("the timer is only meaningful on a streamed call")

    async def _astream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> AsyncIterator[ChatGenerationChunk]:
        for at, content in self.script:
            self.clock.now = at
            yield ChatGenerationChunk(message=AIMessageChunk(content=content))


async def timed(script: list[tuple[float, Content]], *, started_at: float = 0.0) -> StreamTimer:
    clock = FakeClock(started_at)
    timer = StreamTimer(clock=clock)
    model = ScriptedStreamModel(clock=clock, script=script, streaming=True)
    await model.ainvoke("prompt", config={"callbacks": [timer]})
    return timer


def reasoning(at: float) -> tuple[float, Content]:
    return (at, [{"type": "reasoning", "summary": [], "index": 0}])


def thinking(at: float, text: str) -> tuple[float, Content]:
    return (at, [{"type": "thinking", "thinking": text, "index": 0}])


def text(at: float, value: str) -> tuple[float, Content]:
    return (at, [{"type": "text", "text": value, "index": 1}])


async def test_first_token_is_the_first_chunk_with_content_of_any_kind_since_the_start():
    # An empty opening chunk (like the Responses API's `response.created`) is not a token.
    timer = await timed([(10.2, []), reasoning(10.5), text(11.0, '{"a"')], started_at=10.0)
    assert timer.first_token_at == pytest.approx(0.5)


async def test_first_text_is_the_first_chunk_with_visible_text_after_any_reasoning():
    timer = await timed(
        [reasoning(10.5), thinking(11.0, "weighing it"), text(14.0, '{"a"'), text(15.0, ": 1}")],
        started_at=10.0,
    )
    assert timer.first_token_at == pytest.approx(0.5)
    assert timer.first_text_at == pytest.approx(4.0)


async def test_timeline_counts_only_visible_characters():
    timer = await timed([thinking(1.0, "weighing it"), text(2.0, "abc"), text(3.0, "defg")])
    assert timer.timeline == [(2.0, 3), (3.0, 7)]


async def test_the_visible_text_is_kept_in_order_without_reasoning_or_thinking():
    timer = await timed(
        [reasoning(0.5), thinking(1.0, "weighing it"), text(2.0, '{"a"'), (2.5, ": 1}")]
    )
    assert timer.text == '{"a": 1}'
    assert timer.timeline[-1][1] == len(timer.text)


async def test_plain_string_chunks_count_as_visible_text():
    timer = await timed([(1.0, "ab"), (1.5, ""), (2.0, "cde")])
    assert timer.first_token_at == 1.0
    assert timer.timeline == [(1.0, 2), (2.0, 5)]


async def test_time_at_offset_interpolates_between_timeline_points():
    timer = await timed([reasoning(1.0), text(2.0, "abcd"), text(3.0, "efghij")])
    assert timer.time_at_offset(7) == pytest.approx(2.5)
    assert timer.time_at_offset(10) == pytest.approx(3.0)


async def test_an_offset_inside_the_first_text_chunk_arrives_with_that_chunk():
    timer = await timed([reasoning(1.0), text(2.0, "abcd"), text(3.0, "efghij")])
    assert timer.time_at_offset(1) == pytest.approx(2.0)
    assert timer.time_at_offset(4) == pytest.approx(2.0)


async def test_an_offset_the_text_never_reached_has_no_time():
    timer = await timed([text(2.0, "abcd")])
    assert timer.time_at_offset(5) is None


async def test_a_stream_without_text_has_no_times():
    timer = await timed([(1.0, [])])
    assert timer.first_token_at is None
    assert timer.first_text_at is None
    assert timer.timeline == []
    assert timer.time_at_offset(1) is None


def test_an_offset_below_one_character_is_refused():
    timer = StreamTimer(clock=FakeClock())
    with pytest.raises(ValueError, match="offset"):
        timer.time_at_offset(0)
