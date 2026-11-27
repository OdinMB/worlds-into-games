import math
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

# The dollars one run may spend on model calls before Set out is refused: about eleven times the
# projected cost of an 8-threshold run on the live arbiter (concept/decisions.md, "Arbiter
# model": a hard spend cap before any paid test run).
DEFAULT_RUN_SPEND_CAP_USD = 0.10


@dataclass(frozen=True)
class Settings:
    environment: str
    log_level: str
    openai_api_key: str = field(repr=False)
    arbiter: ArbiterMode = "live"
    run_spend_cap_usd: float = DEFAULT_RUN_SPEND_CAP_USD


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


def _run_spend_cap(env: Mapping[str, str]) -> float:
    """RUN_SPEND_CAP_USD, a positive number of dollars."""
    value = env.get("RUN_SPEND_CAP_USD")
    if not value:
        return DEFAULT_RUN_SPEND_CAP_USD
    try:
        cap = float(value)
    except ValueError:
        cap = math.nan
    if not math.isfinite(cap) or cap <= 0:
        raise ValueError(f"RUN_SPEND_CAP_USD must be a positive number of dollars, not {value!r}")
    return cap


def load_settings(env: Mapping[str, str]) -> Settings:
    environment = env.get("ENVIRONMENT", "development")
    return Settings(
        environment=environment,
        log_level=env.get("LOG_LEVEL", "DEBUG").upper(),
        openai_api_key=env.get("OPENAI_API_KEY", ""),
        arbiter=_arbiter(env, environment),
        run_spend_cap_usd=_run_spend_cap(env),
    )


def get_settings() -> Settings:
    return load_settings(os.environ)
