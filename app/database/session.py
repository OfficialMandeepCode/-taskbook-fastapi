"""
Module: app.database.session

Purpose:
    Create and expose the async SQLAlchemy engine and session factory
    used to talk to PostgreSQL.

Responsibilities:
    - Build a single ``AsyncEngine`` from the validated ``DATABASE_URL``.
    - Expose an ``async_session_factory`` that produces ``AsyncSession``
      instances bound to that engine.

Usage:
    This module is intentionally low-level. Request handlers should not
    import it directly; instead they depend on
    ``app.dependencies.database.get_db``, which wraps
    ``async_session_factory`` in a request-scoped context manager.

    from app.database.session import async_session_factory

    async with async_session_factory() as session:
        result = await session.execute(select(User))

Example:
    >>> from app.database.session import engine
    >>> engine.url.drivername
    'postgresql+asyncpg'

Dependencies:
    - SQLAlchemy 2.x async engine (``create_async_engine``).
    - asyncpg: the PostgreSQL async DB-API driver.
    - app.core.config: supplies ``DATABASE_URL`` and echo flag.

Notes:
    - ``pool_pre_ping=True`` guards against stale connections after a
      database restart or a long idle period, trading a small latency
      cost for connection reliability.
    - ``expire_on_commit=False`` keeps ORM instances usable (e.g. for
      building a response schema) after the session commits, without an
      extra round trip.

Author:
    TODO: Assign author name <author@example.com>
"""

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import get_settings

_settings = get_settings()

engine: AsyncEngine = create_async_engine(
    _settings.database_url,
    echo=_settings.database_echo,
    pool_pre_ping=True,
)

async_session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)
