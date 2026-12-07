from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler

from shared.config import config
from shared.trace import TraceIdFilter

_MAX_BYTES = 20 * 1024 * 1024
_BACKUPS = 5


def _rotating_handler(path: str) -> RotatingFileHandler:
    return RotatingFileHandler(path, maxBytes=_MAX_BYTES, backupCount=_BACKUPS, encoding="utf-8")


def setup_logger(log_file: str | None = None) -> logging.Logger:
    if log_file is None:
        log_file = config.LOG_FILE
    os.makedirs(os.path.dirname(log_file), exist_ok=True)

    name = os.getenv("LOG_LOGGER_NAME", config.APP_NAME)
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - [trace=%(trace_id)s] %(message)s"
        )
        trace_filter = TraceIdFilter()
        console_handler = logging.StreamHandler()
        file_handler = _rotating_handler(log_file)
        for handler in (console_handler, file_handler):
            handler.setFormatter(formatter)
            handler.addFilter(trace_filter)
            logger.addHandler(handler)

    return logger


def setup_route_logger() -> logging.Logger:
    """One JSON line per answered query, written to route.log for `tail -f`."""
    route_file = os.path.join(os.path.dirname(config.LOG_FILE), "route.log")
    os.makedirs(os.path.dirname(route_file), exist_ok=True)
    route = logging.getLogger("rag.route")
    route.setLevel(logging.INFO)
    route.propagate = False
    if not route.handlers:
        handler = _rotating_handler(route_file)
        handler.setFormatter(logging.Formatter("%(message)s"))
        route.addHandler(handler)
    return route


logger = setup_logger()
route_logger = setup_route_logger()
