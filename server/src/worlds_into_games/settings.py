import math
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, cast

# Where the server runs. Production alone alerts the owner, hides the routes' documentation and
# insists on the live arbiter and a database, so a name that is only nearly `production` is refused
# rather than taken for development.
ENVIRONMENTS = ("development", "production")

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

# The world the bake-off, the harness and the tests play: a folder's name in the folder of worlds
# (ADR-0059). A server that is told no world holds those of the site instead (ADR-0064).
DEFAULT_SETTING = "salt_caravan"

# The folder of worlds when WORLDS_DIR is not set: the repository's, found from this file as the
# runs' folder is. An installed server has no repository around it, so a host sets WORLDS_DIR.
DEFAULT_WORLDS_DIR = Path(__file__).resolve().parents[3] / "worlds"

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
    # The one world the server holds; None for the site's (`worlds/site.json`; ADR-0064).
    setting: str | None = None
    worlds_dir: Path = DEFAULT_WORLDS_DIR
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


# What a plain name is, for whoever has to be told.
PLAIN_NAME = "lower-case letters, digits and underscores, starting with a letter"


def is_plain_name(value: str) -> bool:
    """Whether `value` can name a world (`SETTING`), so that the world tools make and build none
    that the server would refuse."""
    return re.fullmatch(r"[a-z][a-z0-9_]*", value) is not None


def _plain_name(env: Mapping[str, str], variable: str) -> str | None:
    """A variable that holds a plain name; None where it is unset or empty."""
    value = env.get(variable) or None
    if value is not None and not is_plain_name(value):
        raise ValueError(f"{variable} must be {PLAIN_NAME}, not {value!r}")
    return value


def _environment(env: Mapping[str, str]) -> str:
    """ENVIRONMENT, `development` where it is unset or empty."""
    value = _pasted(env, "ENVIRONMENT") or "development"
    if value not in ENVIRONMENTS:
        raise ValueError(f"ENVIRONMENT must be one of {', '.join(ENVIRONMENTS)}, not {value!r}")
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


def _folder(env: Mapping[str, str], variable: str, default: Path) -> Path:
    """A variable that names a folder; a relative path is taken from the working directory."""
    value = env.get(variable)
    return Path(value) if value else default


def _database_url(env: Mapping[str, str], environment: str) -> str:
    """DATABASE_URL, the address of the database runs are kept in; without it they are kept in
    files, which production refuses, since its disk is lost at every restart (ADR-0046)."""
    value = _pasted(env, "DATABASE_URL")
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


def _pasted(env: Mapping[str, str], variable: str) -> str:
    """A variable pasted into a dashboard, where a space or a line end comes along easily."""
    return env.get(variable, "").strip()


def _ntfy_topic(env: Mapping[str, str]) -> str:
    """NTFY_TOPIC, empty for no alerts. Any other name ntfy would refuse with every alert, which
    only the log would tell. The error leaves the value out, since a topic is a secret."""
    value = _pasted(env, "NTFY_TOPIC")
    if not re.fullmatch(r"[A-Za-z0-9_-]{0,64}", value):
        raise ValueError(
            "NTFY_TOPIC must be the topic's name alone: at most 64 letters, digits, hyphens and "
            "underscores"
        )
    return value


def _ntfy_url(env: Mapping[str, str]) -> str:
    """NTFY_URL, the server alone: alerts are posted to its root, with the topic in the body, so a
    path would lose every one. The error leaves the value out, since it may hold the topic."""
    value = _pasted(env, "NTFY_URL") or DEFAULT_NTFY_URL
    if not re.fullmatch(r"https://[A-Za-z0-9.-]+(:[0-9]+)?/?", value):
        raise ValueError(
            "NTFY_URL must be an https:// address of a server and nothing after it, such as "
            f"{DEFAULT_NTFY_URL}; the topic goes into NTFY_TOPIC"
        )
    return value.rstrip("/")


def load_settings(env: Mapping[str, str]) -> Settings:
    environment = _environment(env)
    return Settings(
        environment=environment,
        log_level=env.get("LOG_LEVEL", "DEBUG").upper(),
        openai_api_key=_pasted(env, "OPENAI_API_KEY"),
        setting=_plain_name(env, "SETTING"),
        worlds_dir=_folder(env, "WORLDS_DIR", DEFAULT_WORLDS_DIR),
        arbiter=_arbiter(env, environment),
        run_spend_cap_usd=_run_spend_cap(env),
        # Where runs are kept without a DATABASE_URL.
        runs_dir=_folder(env, "RUNS_DIR", DEFAULT_RUNS_DIR),
        database_url=_database_url(env, environment),
        # A plain name, since it goes into the connection's options.
        db_schema=_plain_name(env, "DB_SCHEMA") or DEFAULT_DB_SCHEMA,
        db_pool_size=_db_pool_size(env),
        ntfy_topic=_ntfy_topic(env),
        ntfy_token=_pasted(env, "NTFY_TOKEN"),
        ntfy_url=_ntfy_url(env),
    )


def get_settings() -> Settings:
    return load_settings(os.environ)
