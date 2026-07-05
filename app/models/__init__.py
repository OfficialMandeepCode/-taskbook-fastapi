"""
Module: app.models

Purpose:
    Package containing every SQLAlchemy ORM model. Importing this package
    registers all tables on ``app.database.base.Base.metadata``, which is
    required for Alembic autogenerate and for test schema creation.

Responsibilities:
    - Re-export every model class so ``alembic/env.py`` and test fixtures
      can trigger table registration with a single
      ``import app.models`` statement.

Usage:
    import app.models  # noqa: F401  (side effect: registers all tables)
    from app.models.user import User
    from app.models.task import Task

Example:
    >>> import app.models
    >>> from app.database.base import Base
    >>> "users" in Base.metadata.tables
    True

Dependencies:
    - app.database.base: the declarative Base every model inherits from.

Notes:
    - Add new model modules to the import list below whenever a new
      table is introduced, otherwise Alembic will not detect it.

Author:
    TODO: Assign author name <author@example.com>
"""

from app.models.category import Category
from app.models.refresh_token import RefreshToken
from app.models.task import Task
from app.models.user import User

__all__ = ["User", "Category", "Task", "RefreshToken"]
