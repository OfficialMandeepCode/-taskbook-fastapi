"""
Module: app.middleware.timing_middleware

Purpose:
    Measure how long each request takes to process and expose it back to
    the client via an ``X-Process-Time-Ms`` response header.

Responsibilities:
    - Wrap every request/response cycle with a high-resolution timer.
    - Attach the elapsed time, in milliseconds, to the outgoing response
      headers without altering the response body.

Usage:
    from app.middleware.timing_middleware import TimingMiddleware

    app.add_middleware(TimingMiddleware)

Example:
    >>> from app.middleware.timing_middleware import TimingMiddleware
    >>> app.add_middleware(TimingMiddleware)

Dependencies:
    - starlette.middleware.base.BaseHTTPMiddleware.

Notes:
    - Uses ``time.perf_counter()`` rather than ``time.time()`` since it
      is monotonic and intended for measuring short durations.

Author:
    TODO: Assign author name <author@example.com>
"""

import time
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class TimingMiddleware(BaseHTTPMiddleware):
    """ASGI middleware that reports request processing time.

    Purpose:
        Give API consumers and operators visibility into per-request
        latency without needing an external tracing system.

    Usage example:
        >>> app.add_middleware(TimingMiddleware)
    """

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Time the downstream call chain and stamp the response header.

        Args:
            request (Request): The incoming HTTP request.
            call_next (Callable[[Request], Awaitable[Response]]): The
                next handler in the middleware chain.

        Returns:
            Response: The response produced downstream, with an added
            ``X-Process-Time-Ms`` header.

        Raises:
            Exception: Re-raises any exception from downstream handlers
                unchanged.

        Example:
            >>> response = await middleware.dispatch(request, call_next)
        """
        start_time = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response
