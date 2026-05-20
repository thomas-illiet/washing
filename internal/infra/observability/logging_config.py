"""Shared text logging configuration helpers."""

import logging
from collections.abc import Iterable


_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


def configure_text_logging(log_level: str, logger_names: Iterable[str]) -> None:
    """Configure application loggers for concise text output."""
    level = logging.getLevelName(log_level.upper())
    if not isinstance(level, int):
        level = logging.INFO

    root_logger = logging.getLogger()
    if not root_logger.handlers:
        logging.basicConfig(level=level, format=_LOG_FORMAT)

    for logger_name in logger_names:
        logging.getLogger(logger_name).setLevel(level)
