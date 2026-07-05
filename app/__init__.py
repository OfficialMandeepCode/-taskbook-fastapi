"""
Module: app

Purpose:
    Root package for the TaskBook FastAPI application. Marks the ``app``
    directory as an importable Python package and exposes the package
    version used in API metadata and health-check responses.

Responsibilities:
    - Identify the application package for absolute imports (e.g.
      ``from app.core.config import get_settings``).
    - Hold the single source of truth for the application version string.

Usage:
    Import sub-packages using absolute imports rooted at ``app``:
        from app.core.config import get_settings
        from app.models.user import User

Example:
    >>> import app
    >>> app.__version__
    '1.0.0'

Dependencies:
    - None (pure package marker).

Notes:
    - Do not add business logic here. This file must stay minimal so that
      importing the package has no side effects.

Author:
    TODO: Assign author name <author@example.com>
"""

__version__ = "1.0.0"
