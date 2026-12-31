"""What our own chat models (`engine.claude_cli`, the evals' fake) need to answer in the shape the
real integrations do: a message's text, and the metadata of a reply that came to its end."""

from typing import Any

__all__ = ["COMPLETED", "text_of"]

COMPLETED: dict[str, Any] = {"finish_reason": "completed", "normalized_finish_reason": "stop"}


def text_of(content: str | list[str | dict[str, Any]]) -> str:
    """A message's content as one text, its blocks joined."""
    if isinstance(content, str):
        return content
    return "".join(
        block if isinstance(block, str) else str(block.get("text") or "") for block in content
    )
