import math
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, cast

# Who tells the game's encounters (ADR-0022, ADR-0025): `live`, the default, is the arbiter on
# OpenAI; `rehearsal` is the keyless fake, which writes a legal episode for free; `haiku` is
# Claude Haiku through the Claude Code CLI on this machine, for real prose without OpenAI spend.
# The two stand-ins are for development only, run only when named: production refuses them, and
# their stories never measure the arbiter.
ArbiterMode = Literal["live", "rehearsal", "haiku"]
ARBITER_MODES: tuple[ArbiterMode, ...] = ("live", "rehearsal", "haiku")

# The dollars one run may spend on model calls before Set out is refused: about eleven times the
# projected cost of an 8-threshold run on the live arbiter (concept/decisions.md, "Arbiter
# model": a hard spend cap before any paid test run).
DEFAULT_RUN_SPEND_CAP_USD = 0.10

# The folder runs are kept in when neither DATABASE_URL nor RUNS_DIR is set: server/runs
# (gitignored), found from this file rather than the working directory. That holds for the
# editable install development and the harness use. A host never needs it: production keeps its
# runs in Postgres (ADR-0046).
DEFAULT_RUNS_DIR = Path(__file__).resolve().parents[2] / "runs"

# The world the game is played in: a folder's name under `content/data/` (ADR-0052). A name and not
# a path, since the server installs as a package, where a path would depend on the host.
DEFAULT_SETTING = "salt_caravan"

# Where runs live in the database DATABASE_URL names: their schema, and the most connections the
# server opens at once, of the few the shared instance grants the project.
DEFAULT_DB_SCHEMA = "worlds_into_games"
DEFAULT_DB_POOL_SIZE = 3

# The ntfy server the owner's alerts go through (ADR-0054).
DEFAULT_NTFY_URL = "https://ntfy.sh"


@dataclass(frozen=True)
class Settings:
    environment: str
    log_level: str
    openai_api_key: str = field(repr=False)
    setting: str = DEFAULT_SETTING
    arbiter: ArbiterMode = "live"
    run_spend_cap_usd: float = DEFAULT_RUN_SPEND_CAP_USD
    runs_dir: Path = DEFAULT_RUNS_DIR
    # Empty where runs are kept in files. It holds the database's password, so it stays out of
    # the repr.
    database_url: str = field(default="", repr=False)
    db_schema: str = DEFAULT_DB_SCHEMA
    db_pool_size: int = DEFAULT_DB_POOL_SIZE
    # Where the owner is alerted. Whoever knows the topic can read and post to it, so it is as
    # secret as the token.
    ntfy_topic: str = field(default="", repr=False)
    ntfy_token: str = field(default="", repr=False)
    ntfy_url: str = DEFAULT_NTFY_URL


def _plain_name(env: Mapping[str, str], variable: str, default: str) -> str:
    """A variable that names something by lower-case letters, digits and underscores."""
    value = env.get(variable) or default
    if not re.fullmatch(r"[a-z][a-z0-9_]*", value):
        raise ValueError(
            f"{variable} must be lower-case letters, digits and underscores, starting with a "
            f"letter, not {value!r}"
        )
    return value


def _arbiter(env: Mapping[str, str], environment: str) -> ArbiterMode:
    """ARBITER, defaulting to `live` everywhere (ADR-0025); the stand-ins run only when named,
    and never in production."""
    production = environment == "production"
    value = env.get("ARBITER") or "live"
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


def _runs_dir(env: Mapping[str, str]) -> Path:
    """RUNS_DIR, the folder runs are kept in where no DATABASE_URL is set; a relative path is
    taken from the working directory."""
    value = env.get("RUNS_DIR")
    return Path(value) if value else DEFAULT_RUNS_DIR


def _database_url(env: Mapping[str, str], environment: str) -> str:
    """DATABASE_URL, the address of the database runs are kept in; without it they are kept in
    files, which production refuses, since its disk is lost at every restart (ADR-0046)."""
    value = env.get("DATABASE_URL", "")
    if environment == "production" and not value:
        raise ValueError("DATABASE_URL must be set in production, which keeps its runs in Postgres")
    return value


def _db_pool_size(env: Mapping[str, str]) -> int:
    """DB_POOL_SIZE, a positive whole number of connections."""
    value = env.get("DB_POOL_SIZE")
    if not value:
        return DEFAULT_DB_POOL_SIZE
    if not re.fullmatch(r"[0-9]+", value) or int(value) == 0:
        raise ValueError(f"DB_POOL_SIZE must be a positive whole number, not {value!r}")
    return int(value)


def load_settings(env: Mapping[str, str]) -> Settings:
    environment = env.get("ENVIRONMENT", "development")
    return Settings(
        environment=environment,
        log_level=env.get("LOG_LEVEL", "DEBUG").upper(),
        openai_api_key=env.get("OPENAI_API_KEY", ""),
        setting=_plain_name(env, "SETTING", DEFAULT_SETTING),
        arbiter=_arbiter(env, environment),
        run_spend_cap_usd=_run_spend_cap(env),
        runs_dir=_runs_dir(env),
        database_url=_database_url(env, environment),
        # A plain name, since it goes into the connection's options.
        db_schema=_plain_name(env, "DB_SCHEMA", DEFAULT_DB_SCHEMA),
        db_pool_size=_db_pool_size(env),
        # Pasted into a dashboard, where a space or a line end comes along easily.
        ntfy_topic=env.get("NTFY_TOPIC", "").strip(),
        ntfy_token=env.get("NTFY_TOKEN", "").strip(),
        ntfy_url=env.get("NTFY_URL", "").strip() or DEFAULT_NTFY_URL,
    )


def get_settings() -> Settings:
    return load_settings(os.environ)
