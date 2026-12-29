"""The bake-off's arms: each one model configuration it compares, by name, and the order reports
list them in (the registry's).

An arm is a tier and an effort label, so its model id and provider come from `engine.llm`, where
model ids and default efforts live. Every arm runs on OpenAI: the owner keeps no model from
another provider, not even as a backup ("When the judge fails", concept/decisions.md;
ADR-0012). An arm on a tier and effort already in use is one line here. A new effort label also
needs its reasoning-token assumption in `REASONING_TOKENS` (evals/cost.py), or the run must
project from a measured one; a new model also needs its tier entry in engine/llm.py and its
verified price in `COST_PER_MILLION` (engine/cost.py), without which a paid run refuses it. A
`candidate` is a possible pick for the game; a `reference` is reported beside them and never
ranked as one.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

from worlds_into_games.engine.llm import ModelTier, Provider, model_id, model_provider

__all__ = ["ARMS", "DEFAULT_ARMS", "Arm", "ArmRole", "in_registry_order", "select_arms"]

ArmRole = Literal["candidate", "reference"]


@dataclass(frozen=True)
class Arm:
    name: str
    tier: ModelTier
    effort: str
    role: ArmRole

    @property
    def model(self) -> str:
        """The model id the arm calls, which is also its key for prices."""
        return model_id(self.tier)

    @property
    def provider(self) -> Provider:
        return model_provider(self.tier)


ARMS: Mapping[str, Arm] = MappingProxyType(
    {
        arm.name: arm
        for arm in (
            # GPT-6 Luna, the arbiter, at three efforts.
            Arm("luna-low", ModelTier.small, "low", "candidate"),
            Arm("luna-medium", ModelTier.small, "medium", "candidate"),
            Arm("luna-high", ModelTier.small, "high", "candidate"),
            # GPT-6 Sol answers "is the tier the limit?"; the game would not run on it.
            Arm("sol-medium", ModelTier.medium, "medium", "reference"),
        )
    }
)

# A run without --arms: every arm.
DEFAULT_ARMS: tuple[str, ...] = ("luna-low", "luna-medium", "luna-high", "sol-medium")


def select_arms(names: Sequence[str] | None) -> list[Arm]:
    """The named arms in the order given, or the default arms for none; `ValueError` naming
    any name that is no arm."""
    chosen = list(dict.fromkeys(names or DEFAULT_ARMS))
    unknown = [name for name in chosen if name not in ARMS]
    if unknown:
        raise ValueError(
            f"no arm is named {', '.join(map(repr, unknown))}; the arms are {', '.join(ARMS)}"
        )
    return [ARMS[name] for name in chosen]


def in_registry_order(names: Iterable[str]) -> list[str]:
    """`names` in the order `ARMS` lists them; a name it no longer has (an arm of an older run)
    comes after, in the order given."""
    registry = list(ARMS)

    def place(name: str) -> int:
        return registry.index(name) if name in registry else len(registry)

    return sorted(names, key=place)
