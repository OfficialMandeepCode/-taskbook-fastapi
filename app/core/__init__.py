"""
Module: app.core

Purpose:
    Package containing cross-cutting, framework-level concerns that the
    entire application depends on: configuration, security primitives,
    logging setup, and shared constants.

Responsibilities:
    - House code that has no business logic and no persistence concerns,
      but that every other layer (repositories, services, routers) may
      import.

Usage:
    from app.core.config import get_settings
    from app.core.security import hash_password, create_access_token

Example:
    >>> from app.core.config import get_settings
    >>> settings = get_settings()
    >>> settings.app_name
    'TaskBook API'

Dependencies:
    - None beyond the standard library and third-party packages used by
      the individual modules in this package.

Notes:
    - Keep this package free of imports from app.models, app.services, or
      app.repositories to avoid circular imports; core must sit below
      every other layer in the dependency graph.

Author:
    TODO: Assign author name <author@example.com>
"""
