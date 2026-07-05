"""
Module: app.middleware

Purpose:
    Package containing the application's ASGI middleware: request/
    response logging and response-time measurement. CORS is configured
    directly on the FastAPI app in ``app.main`` via Starlette's built-in
    ``CORSMiddleware``, and centralized exception handling is registered
    via ``app.exceptions.handlers`` rather than as middleware, since
    FastAPI exception handlers are the framework-idiomatic mechanism for
    that concern.

Responsibilities:
    - Provide ``RequestLoggingMiddleware``, logging every request/response
      pair with method, path, status code, and duration.
    - Provide ``TimingMiddleware``, attaching an ``X-Process-Time-Ms``
      response header for client-observable latency.

Usage:
    from app.middleware.logging_middleware import RequestLoggingMiddleware
    from app.middleware.timing_middleware import TimingMiddleware

    app.add_middleware(TimingMiddleware)
    app.add_middleware(RequestLoggingMiddleware)

Example:
    >>> from app.middleware.logging_middleware import RequestLoggingMiddleware
    >>> issubclass(RequestLoggingMiddleware, object)
    True

Dependencies:
    - starlette.middleware.base.BaseHTTPMiddleware.
    - app.core.logging.

Notes:
    - Middleware added later via ``app.add_middleware`` runs earlier in
      the request phase (Starlette wraps middleware in reverse
      registration order); see ``app.main`` for the actual ordering used.

Author:
    TODO: Assign author name <author@example.com>
"""
