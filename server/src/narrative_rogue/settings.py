import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal, cast

# Who tells the game's encounters (ADR-0022): `live` is the arbiter on OpenAI; `rehearsal` is
# the keyless fake, which writes a legal episode for free; `haiku` is Claude Haiku through the
# Claude Code CLI on this machine, for real prose without OpenAI spend. The two stand-ins are for
# development only: production refuses them, and their stories never measure the arbiter.
ArbiterMode = Literal["live", "rehearsal", "haiku"]
ARBITER_MODES: tuple[ArbiterMode, ...] = ("live", "rehearsal", "haiku")


@dataclass(frozen=True)
class Settings:
    environment: str
    log_level: str
    openai_api_key: str = field(repr=False)
    arbiter: ArbiterMode = "live"


def _arbiter(env: Mapping[str, str], environment: str) -> ArbiterMode:
    """ARBITER, defaulting to `live` in production and to `rehearsal` anywhere else, so a
    development server spends nothing unless it is asked to."""
    production = environment == "production"
    value = env.get("ARBITER") or ("live" if production else "rehearsal")
    if value not in ARBITER_MODES:
        raise ValueError(f"ARBITER must be one of {', '.join(ARBITER_MODES)}, not {value!r}")
    if production and value != "live":
        raise ValueError(f"ARBITER={value} is for development only; production runs live")
    return cast(ArbiterMode, value)


def load_settings(env: Mapping[str, str]) -> Settings:
    environment = env.get("ENVIRONMENT", "development")
    return Settings(
        environment=environment,
        log_level=env.get("LOG_LEVEL", "DEBUG").upper(),
        openai_api_key=env.get("OPENAI_API_KEY", ""),
        arbiter=_arbiter(env, environment),
    )


def get_settings() -> Settings:
    return load_settings(os.environ)
