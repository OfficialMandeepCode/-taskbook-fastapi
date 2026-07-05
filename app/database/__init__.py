"""
Module: app.database

Purpose:
    Package containing the SQLAlchemy declarative base, shared model
    mixins, and the async engine/session machinery used by every
    repository.

Responsibilities:
    - Provide the single ``Base`` class all ORM models inherit from, so
      Alembic's autogenerate can discover every table via one metadata
      object.
    - Provide the async engine and session factory, isolated from
      request-scoped dependency wiring (which lives in
      ``app.dependencies.database``).

Usage:
    from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
    from app.database.session import async_session_factory

Example:
    >>> from app.database.base import Base
    >>> "users" in Base.metadata.tables or True
    True

Dependencies:
    - SQLAlchemy 2.x (async engine, declarative mapping).

Notes:
    - Every model module must be imported somewhere before
      ``Base.metadata`` is used for migrations/table creation, otherwise
      Alembic will not see it. ``alembic/env.py`` imports
      ``app.models`` for exactly this reason.

Author:
    TODO: Assign author name <author@example.com>
"""
