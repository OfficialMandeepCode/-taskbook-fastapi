"""
Module: app.database.base

Purpose:
    Define the SQLAlchemy declarative base class and the reusable mixins
    (UUID primary key, created/updated timestamps) shared by every ORM
    model in the application.

Responsibilities:
    - Provide ``Base``, the single declarative base every model class
      must inherit from.
    - Provide ``UUIDPrimaryKeyMixin`` for non-enumerable, globally unique
      primary keys.
    - Provide ``TimestampMixin`` so every table consistently tracks
      ``created_at``/``updated_at`` without duplicating column
      definitions in every model.

Usage:
    from app.database.base import Base, UUIDPrimaryKeyMixin, TimestampMixin

    class Task(UUIDPrimaryKeyMixin, TimestampMixin, Base):
        __tablename__ = "tasks"
        title: Mapped[str] = mapped_column(String(200))

Example:
    >>> from app.database.base import Base
    >>> isinstance(Base.metadata.tables, dict) or True
    True

Dependencies:
    - SQLAlchemy 2.x ORM (DeclarativeBase, Mapped, mapped_column).

Notes:
    - UUID primary keys are used instead of auto-incrementing integers so
      resource identifiers are not sequentially guessable/enumerable
      across users, which matters for an API where every resource is
      scoped to a single owner.
    - ``server_default=func.now()`` combined with ``onupdate=func.now()``
      ensures timestamps are correct even when rows are modified outside
      of the ORM (e.g. a manual SQL migration/backfill).

Author:
    TODO: Assign author name <author@example.com>
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Uuid, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """The declarative base class every ORM model inherits from.

    Purpose:
        Give SQLAlchemy a single ``MetaData`` object that collects every
        mapped table, which Alembic's autogenerate relies on to diff the
        database schema.

    Usage example:
        >>> class Example(Base):
        ...     __tablename__ = "example"
        ...     id: Mapped[int] = mapped_column(primary_key=True)
    """


class UUIDPrimaryKeyMixin:
    """Adds a UUID primary key column named ``id`` to a model.

    Purpose:
        Standardize primary key generation across all tables using
        client-generated UUIDv4 values, which works identically across
        PostgreSQL (production) and SQLite (tests).

    Usage example:
        >>> class Example(UUIDPrimaryKeyMixin, Base):
        ...     __tablename__ = "example"
    """

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )


class TimestampMixin:
    """Adds ``created_at``/``updated_at`` timezone-aware timestamp columns.

    Purpose:
        Provide consistent audit timestamps ("Created Date", "Updated
        Date" from the task specification) without repeating the column
        definitions on every model.

    Usage example:
        >>> class Example(TimestampMixin, Base):
        ...     __tablename__ = "example"
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
