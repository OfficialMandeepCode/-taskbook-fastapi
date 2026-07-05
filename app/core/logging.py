"""
Module: app.core.logging

Purpose:
    Configure centralized, structured logging for the entire application
    using the standard library ``logging`` module, and expose a single
    ``get_logger`` helper so every module logs consistently.

Responsibilities:
    - Configure a root logging setup (formatters, handlers, levels) once
      at application startup, driven by the ``LOG_LEVEL`` environment
      setting.
    - Provide named loggers for application code, request/response
      middleware, authentication events, and database errors.
    - Ensure uvicorn's own loggers share the same formatting for a
      consistent log stream.

Usage:
    Call ``configure_logging()`` once, during application startup
    (see ``app.main``'s lifespan handler). Elsewhere, obtain a logger via:

        from app.core.logging import get_logger
        logger = get_logger(__name__)
        logger.info("Task %s created for user %s", task_id, user_id)

Example:
    >>> from app.core.logging import configure_logging, get_logger
    >>> configure_logging()
    >>> logger = get_logger("app.example")
    >>> logger.info("Application started")

Dependencies:
    - app.core.config: supplies the configured LOG_LEVEL.
    - Standard library ``logging``.

Notes:
    - Never log secrets, passwords, or full JWTs. Only log identifiers
      (user id, task id, token ``jti``) needed for traceability.
    - This module deliberately avoids third-party logging libraries to
      keep the dependency footprint small; swap the handler
      configuration here if structured JSON logging to a log shipper is
      required later.

Author:
    TODO: Assign author name <author@example.com>
"""

import logging
import sys

from app.core.config import get_settings

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%dT%H:%M:%S%z"

_configured = False


def configure_logging() -> None:
    """Configure the root logger and align third-party loggers with it.

    Args:
        None.

    Returns:
        None.

    Raises:
        None.

    Example:
        >>> configure_logging()  # safe to call multiple times
    """
    global _configured
    if _configured:
        return

    settings = get_settings()
    level = getattr(logging, settings.log_level.upper(), logging.INFO)

    handler = logging.StreamHandler(stream=sys.stdout)
    handler.setFormatter(logging.Formatter(fmt=_LOG_FORMAT, datefmt=_DATE_FORMAT))

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(level)

    # Align uvicorn's own loggers with the application's format/level so
    # the whole process emits a single consistent log stream.
    for uvicorn_logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uvicorn_logger = logging.getLogger(uvicorn_logger_name)
        uvicorn_logger.handlers = [handler]
        uvicorn_logger.propagate = False
        uvicorn_logger.setLevel(level)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a named logger configured with the application's settings.

    Args:
        name (str): The logger name, conventionally ``__name__`` of the
            calling module.

    Returns:
        logging.Logger: A standard library logger. If ``configure_logging``
        has not yet run, it is invoked automatically so callers never log
        through an unconfigured handler.

    Raises:
        None.

    Example:
        >>> logger = get_logger(__name__)
        >>> logger.name
        'app.core.logging'
    """
    if not _configured:
        configure_logging()
    return logging.getLogger(name)
