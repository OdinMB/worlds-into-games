"""Times a streamed model call: when its first token arrived, when its first visible text did,
and when its visible text reached each length. `visible_text` is the reading of a chunk that
the timer and the arbiter's live episode (`arbiter.live_episode`) share."""

import time
from collections.abc import Callable
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler

__all__ = ["StreamTimer", "visible_text"]


def visible_text(content: str | list[str | dict[str, Any]]) -> str:
    """The text a reader would see in a chunk: plain strings and text blocks, not reasoning,
    thinking or refusal blocks."""
    if isinstance(content, str):
        return content
    return "".join(
        block if isinstance(block, str) else str(block.get("text") or "")
        for block in content
        if isinstance(block, str) or block.get("type") == "text"
    )


class StreamTimer(BaseCallbackHandler):
    """A callback handler for one streamed call, passed through generate_structured(callbacks=).

    Times are seconds since the timer was created, so create it right before the call.
    `first_token_at` is the first chunk with content of any kind, reasoning or thinking
    included, and `first_text_at` the first with visible text; `timeline` holds (time,
    cumulative visible characters) for each chunk that added visible text, and `text` is that
    visible text so far, so an offset found in it can be timed.
    """

    # Take each reading on the event loop as the chunk arrives, not later in an executor.
    run_inline = True

    def __init__(self, clock: Callable[[], float] = time.perf_counter) -> None:
        self._clock = clock
        self._started = clock()
        self._visible_chars = 0
        self._visible: list[str] = []
        self.first_token_at: float | None = None
        self.timeline: list[tuple[float, int]] = []

    def on_llm_new_token(
        self, token: str | list[str | dict[str, Any]], **kwargs: Any
    ) -> None:
        # langchain-core passes the chunk's whole content here, blocks included.
        if not token:
            return
        now = self._clock() - self._started
        if self.first_token_at is None:
            self.first_token_at = now
        visible = visible_text(token)
        if visible:
            self._visible.append(visible)
            self._visible_chars += len(visible)
            self.timeline.append((now, self._visible_chars))

    @property
    def first_text_at(self) -> float | None:
        """When the first visible text arrived, after any reasoning or thinking; None if none
        did."""
        return self.timeline[0][0] if self.timeline else None

    @property
    def text(self) -> str:
        """The visible text streamed so far, in the unit `time_at_offset` counts."""
        return "".join(self._visible)

    def time_at_offset(self, n: int) -> float | None:
        """When the visible text reached `n` characters, or None if it never did.

        Characters inside the first text chunk arrive with it. Past that, the time is
        interpolated between the chunk before and the chunk that crossed `n`, since a chunk's
        tokens were generated over the gap between the two.
        """
        if n < 1:
            raise ValueError(f"offset must be at least 1 character, got {n}")
        previous: tuple[float, int] | None = None
        for at, chars in self.timeline:
            if chars >= n:
                if previous is None:
                    return at
                before_at, before_chars = previous
                share = (n - before_chars) / (chars - before_chars)
                return before_at + share * (at - before_at)
            previous = (at, chars)
        return None
