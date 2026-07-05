"""
Module: app.exceptions

Purpose:
    Package containing the application's custom exception hierarchy and
    the centralized handlers that translate those exceptions (plus
    framework-level errors) into a consistent JSON error response.

Responsibilities:
    - Define domain-meaningful exception types (not found, duplicate,
      authentication, authorization, business rule violation) that
      carry an HTTP status code and message.
    - Register FastAPI exception handlers exactly once, at application
      startup, so every layer above the repository can simply ``raise``
      instead of constructing HTTP responses by hand.

Usage:
    from app.exceptions.base import NotFoundException
    from app.exceptions.handlers import register_exception_handlers

    raise NotFoundException(message="Task not found.")
    register_exception_handlers(app)

Example:
    >>> from app.exceptions.base import NotFoundException
    >>> exc = NotFoundException(message="Task not found.")
    >>> exc.status_code
    404

Dependencies:
    - fastapi / starlette: for handler registration and request/response
      types (used in handlers.py).

Notes:
    - This package sits low in the dependency graph: it must not import
      from app.services, app.repositories, or app.routers.

Author:
    TODO: Assign author name <author@example.com>
"""
