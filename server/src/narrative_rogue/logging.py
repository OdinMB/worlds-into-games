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
    logger.add(sys.stderr, level=log_level)
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)
