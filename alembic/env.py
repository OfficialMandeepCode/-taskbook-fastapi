"""
Module: alembic.env

Purpose:
    Alembic's runtime environment script. Wires Alembic's migration
    context to the application's async SQLAlchemy engine and metadata,
    so ``alembic revision --autogenerate`` and ``alembic upgrade``
    operate against the same models and database URL as the running
    application.

Responsibilities:
    - Load ``DATABASE_URL`` from ``app.core.config.get_settings()``
      rather than duplicating it in ``alembic.ini``.
    - Import ``app.models`` so every table is registered on
      ``Base.metadata`` before Alembic diffs the schema.
    - Support both "offline" mode (emit SQL without a live connection)
      and "online" mode (connect and apply migrations), using an async
      engine for the latter since the application driver is
      ``asyncpg``.

Usage:
    alembic revision --autogenerate -m "add tasks table"
    alembic upgrade head
    alembic downgrade -1

Example:
    This file is invoked by the ``alembic`` CLI; it is not imported
    directly by application code.

Dependencies:
    - alembic.
    - sqlalchemy.ext.asyncio.async_engine_from_config.
    - app.core.config, app.database.base, app.models.

Notes:
    - ``poolclass=pool.NullPool`` avoids leaving pooled connections open
      after a one-shot migration command exits.

Author:
    TODO: Assign author name <author@example.com>
"""

import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

import app.models  # noqa: F401  (side effect: registers all tables)
from alembic import context
from app.core.config import get_settings
from app.database.base import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

config.set_main_option("sqlalchemy.url", get_settings().database_url)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Emit migration SQL without connecting to a live database.

    Args:
        None.

    Returns:
        None.

    Raises:
        None.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def _do_run_migrations(connection: Connection) -> None:
    """Configure the Alembic context on a live, synchronous connection.

    Args:
        connection (Connection): A synchronous connection obtained via
            ``AsyncConnection.run_sync``.

    Returns:
        None.

    Raises:
        None.
    """
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Connect using the async engine and apply migrations.

    Args:
        None.

    Returns:
        None.

    Raises:
        None.
    """
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(_do_run_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
