"""What a telling (`run.telling`) says when an attempt, or all of it, failed. Apart from it, so that
the views can name these without loading what tells an encounter."""

from dataclasses import dataclass
from typing import Literal

__all__ = ["Retold", "UntoldKind"]


@dataclass(frozen=True)
class Retold:
    """An attempt failed after parts of it were shown: the player discards them."""


# Why the last attempt failed: the arbiter's own failure kinds, a timeout, a transport error, two
# or more inventions one of which moved an outcome, or an error that ended the telling at once.
UntoldKind = Literal[
    "refusal",
    "invalid",
    "truncated",
    "rejected",
    "timeout",
    "transport",
    "moved-outcome",
    "error",
]
