import os
from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    environment: str
    log_level: str
    openai_api_key: str = field(repr=False)


def load_settings(env: Mapping[str, str]) -> Settings:
    return Settings(
        environment=env.get("ENVIRONMENT", "development"),
        log_level=env.get("LOG_LEVEL", "DEBUG").upper(),
        openai_api_key=env.get("OPENAI_API_KEY", ""),
    )


def get_settings() -> Settings:
    return load_settings(os.environ)
