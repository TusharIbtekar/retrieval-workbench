"""Structured logging with rich console output."""

import logging

from rich.logging import RichHandler

from core.config import settings


def get_logger(name: str) -> logging.Logger:
    """Get a named logger with rich console output.

    Usage:
        from core.logging import get_logger
        logger = get_logger(__name__)
        logger.info("Embedding 42 chunks", extra={"chunk_count": 42})
    """
    logger = logging.getLogger(name)

    if not logger.handlers:
        handler = RichHandler(
            rich_tracebacks=True,
            show_path=False,
            markup=True,
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)

    logger.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))
    return logger
