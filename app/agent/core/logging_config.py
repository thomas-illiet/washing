"""Logging configuration for the dedicated agent service."""

import logging


_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


def configure_agent_logging(log_level: str) -> None:
    """Configure agent loggers for concise text output."""
    level = logging.getLevelName(log_level.upper())
    if not isinstance(level, int):
        level = logging.INFO

    root_logger = logging.getLogger()
    if not root_logger.handlers:
        logging.basicConfig(level=level, format=_LOG_FORMAT)

    for logger_name in ("app.agent", "internal.infra.observability"):
        logging.getLogger(logger_name).setLevel(level)
