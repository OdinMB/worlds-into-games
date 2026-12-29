import logging
import sys

from loguru import logger


class InterceptHandler(logging.Handler):
    """Route stdlib logging through Loguru."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
        logger.opt(depth=6, exception=record.exc_info).log(level, record.getMessage())


def setup_logging(log_level: str) -> None:
    logger.remove()
    # `diagnose` would print the values of a traceback's variables, the database's address and the
    # API keys among them.
    logger.add(sys.stderr, level=log_level, diagnose=False)
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
    # The database's pool reports each connection it lends and takes back, several lines per store
    # call; only what goes wrong is worth a line.
    logging.getLogger("psycopg").setLevel(logging.WARNING)
    # At DEBUG, these can log a header they could not send with its value: `httpcore` sends ntfy's
    # token with the owner's alerts, `httpcore2` the key of the OpenAI SDK. And `httpx` writes a
    # line per alert.
    for name in ("httpx", "httpcore", "httpcore2"):
        logging.getLogger(name).setLevel(logging.WARNING)
