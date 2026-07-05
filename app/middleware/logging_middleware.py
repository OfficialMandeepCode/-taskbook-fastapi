"""
Module: app.middleware.logging_middleware

Purpose:
    Log every incoming request and its resulting response (method, path,
    status code, and duration) through the centralized logging
    configuration.

Responsibilities:
    - Emit one log line when a request starts.
    - Emit one log line when the response is ready, including the
      resulting HTTP status code and elapsed time.
    - Log at ``ERROR`` level (with traceback) if an unhandled exception
      escapes the route handler, before re-raising so the exception
      handlers in ``app.exceptions.handlers`` can still build the client
      response.

Usage:
    from app.middleware.logging_middleware import RequestLoggingMiddleware

    app.add_middleware(RequestLoggingMiddleware)

Example:
    >>> from app.middleware.logging_middleware import RequestLoggingMiddleware
    >>> app.add_middleware(RequestLoggingMiddleware)

Dependencies:
    - starlette.middleware.base.BaseHTTPMiddleware.
    - app.core.logging.get_logger.

Notes:
    - Never logs request/response bodies, headers, or query strings
      verbatim, since they may contain credentials or personal data;
      only method, path, status, and timing are recorded.

Author:
    TODO: Assign author name <author@example.com>
"""

import time
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import get_logger

logger = get_logger("app.request")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """ASGI middleware that logs every request/response pair.

    Purpose:
        Provide a consistent audit trail of API traffic for observability
        and incident investigation.

    Usage example:
        >>> app.add_middleware(RequestLoggingMiddleware)
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Log the request, call the next handler, and log the response.

        Args:
            request (Request): The incoming HTTP request.
            call_next (Callable[[Request], Awaitable[Response]]): The
                next handler in the middleware chain.

        Returns:
            Response: The response produced downstream, unmodified.

        Raises:
            Exception: Re-raises any exception from downstream handlers
                after logging it, so ``app.exceptions.handlers`` can
                still translate it into a client response.

        Example:
            >>> response = await middleware.dispatch(request, call_next)
        """
        start_time = time.perf_counter()
        logger.info("--> %s %s", request.method, request.url.path)

        try:
            response = await call_next(request)
        except Exception:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            logger.exception(
                "<-- %s %s failed after %.2fms", request.method, request.url.path, elapsed_ms
            )
            raise

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        logger.info(
            "<-- %s %s %s (%.2fms)",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response
