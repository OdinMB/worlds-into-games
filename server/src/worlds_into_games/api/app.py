"""The composition root: the setting `SETTING` names, a folder of `WORLDS_DIR`, loaded once
(ADR-0052, ADR-0059), the run store (the database `DATABASE_URL` names, else the files in
`RUNS_DIR`; ADR-0046), the tellings over the model `ARBITER` names (ADR-0022, ADR-0025), the owner's
alerts, in production only (ADR-0054), the spend cap per run, and the routes.

`create_app` builds the app from one `Settings`, so a test can start one on its own settings with
`with TestClient(create_app(settings))`, or on content, a store and tellings of its own
(`AppParts`), as the route tests and the simulator do; `app` is built from the process
environment, for uvicorn's `worlds_into_games.api.app:app`.
"""

from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager, contextmanager
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI
from loguru import logger

from worlds_into_games.alerts.ledger import AlertLedger
from worlds_into_games.alerts.owner import NO_ALERTS, Alerts, OwnerAlerts
from worlds_into_games.api.runs import router as runs_router
from worlds_into_games.api.stand_ins import stand_in_for
from worlds_into_games.api.tellings import Tellings
from worlds_into_games.arbiter import system_prompt
from worlds_into_games.content.library import Content
from worlds_into_games.content.loader import load_content, setting_dir
from worlds_into_games.logging import setup_logging
from worlds_into_games.run.file_store import FileRunStore
from worlds_into_games.run.postgres_store import PostgresRunStore
from worlds_into_games.run.roll import shortages
from worlds_into_games.run.store import RunStore
from worlds_into_games.settings import Settings, get_settings

__all__ = ["AppParts", "app", "check_arbiter_can_tell", "create_app"]


def check_arbiter_can_tell(settings: Settings) -> None:
    """Refuse to start a live arbiter without its key, rather than fail every encounter
    (ADR-0025)."""
    if settings.arbiter == "live" and not settings.openai_api_key:
        raise RuntimeError(
            "The live arbiter needs OPENAI_API_KEY (in server/.env). Without it, start with "
            "ARBITER=haiku (Claude Haiku through the Claude Code CLI, no OpenAI spend) or "
            "ARBITER=rehearsal (free placeholder episodes)."
        )


def _playable_content(worlds_dir: Path, name: str) -> Content:
    """The setting called `name` in `worlds_dir`, ready for a run: `ValueError` or `ContentError`
    for one that is not there or cannot be read, then `ValueError` listing both what it lacks for
    a run and why its example cannot be shown to the arbiter. Found here, none of it waits for a
    player (ADR-0052)."""
    content = load_content(setting_dir(worlds_dir, name))
    wrong = list(shortages(content))
    try:
        # Built for its problems; the first telling then finds it ready.
        system_prompt(content.setting)
    except ValueError as error:
        wrong.append(str(error))
    if wrong:
        listed = "\n".join(f"  {reason}" for reason in wrong)
        raise ValueError(f"no run can be played in the setting {name!r}:\n{listed}")
    logger.info("The game is played in the setting {}", name)
    if content.setting.example is None:
        logger.warning(
            "The setting {} has no example.yaml, so the arbiter is shown no encounter told well; "
            "expect it to judge worse",
            name,
        )
    return content


@contextmanager
def _run_store(settings: Settings, content_hash: str) -> Iterator[RunStore]:
    """The store the settings name, open: Postgres where they hold a database's address, else
    files. Opening Postgres blocks the event loop until the database answers, which at startup
    holds up nobody."""
    if not settings.database_url:
        yield FileRunStore(settings.runs_dir, content_hash=content_hash)
        return
    with PostgresRunStore(
        settings.database_url,
        schema=settings.db_schema,
        pool_size=settings.db_pool_size,
        content_hash=content_hash,
    ) as store:
        yield store


def _owner_alerts(settings: Settings, store: RunStore) -> Alerts:
    """The owner's alerts, counted beside the runs in Postgres; none outside production, whatever
    else is set, since `npm run dev` loads the owner's own `.env`, and none without a topic. A
    game that cannot alert its owner is still a game, so trouble with the table stops nothing."""
    production = settings.environment == "production"
    if not production or not settings.ntfy_topic or not isinstance(store, PostgresRunStore):
        logger.info("The owner gets no alerts from this server")
        return NO_ALERTS
    ledger = AlertLedger(store.pool)
    try:
        ledger.create_missing()
    except Exception as error:
        logger.error("The owner gets no alerts: their table failed: {}", type(error).__name__)
        return NO_ALERTS
    return OwnerAlerts(
        ledger, url=settings.ntfy_url, topic=settings.ntfy_topic, token=settings.ntfy_token
    )


async def health() -> dict[str, str]:
    return {"status": "ok"}


@dataclass(frozen=True)
class AppParts:
    """What a test or a simulator hands `create_app` in place of what its lifespan builds: the
    content, the run store and the tellings, which the caller closes, and optionally where a new
    run's seed comes from (a fresh random one otherwise) and who hears the routes' alerts (nobody
    otherwise)."""

    content: Content
    store: RunStore
    tellings: Tellings
    seed: Callable[[], int] | None = None
    alerts: Alerts = NO_ALERTS


def create_app(
    settings: Settings | None = None,
    *,
    parts: AppParts | None = None,
    configure_logging: bool = True,
) -> FastAPI:
    """The app over `settings`, the process environment's when None: logging at their level
    unless `configure_logging` is off, the spend cap on the app's state, and a lifespan that
    refuses a live arbiter without its key and a setting no run can be played in, then puts the
    content, the run store, the tellings and the owner's alerts on the app's state, and stops
    every telling on shutdown.

    Given `parts`, the app runs on them instead: they are on its state from the start, so a
    client that runs no lifespan (httpx's `ASGITransport`) reaches them too, and the lifespan
    neither loads content nor closes the tellings."""
    if settings is None:
        settings = get_settings()
    if configure_logging:
        setup_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        check_arbiter_can_tell(settings)
        if parts is not None:
            yield
            return
        logger.info("Encounters are told by the {} arbiter", settings.arbiter)
        content = _playable_content(settings.worlds_dir, settings.setting)
        # The tellings close first, since they may still be saving to the store and alert the owner
        # as they end; then the alerts, which count in the store's database; then the store.
        with _run_store(settings, content.content_hash()) as store:
            alerts = _owner_alerts(settings, store)
            tellings = Tellings(store, content, stand_in_for(settings.arbiter), alerts=alerts)
            app.state.content = content
            app.state.store = store
            app.state.tellings = tellings
            app.state.alerts = alerts
            try:
                yield
            finally:
                await tellings.close()
                await alerts.close()

    built = FastAPI(title="Salt Caravan", version="0.1.0", lifespan=lifespan)
    built.state.spend_cap = settings.run_spend_cap_usd
    if parts is not None:
        built.state.content = parts.content
        built.state.store = parts.store
        built.state.tellings = parts.tellings
        built.state.seed = parts.seed
        built.state.alerts = parts.alerts
    built.include_router(runs_router)
    built.add_api_route("/api/health", health, methods=["GET"])
    return built


app = create_app()
