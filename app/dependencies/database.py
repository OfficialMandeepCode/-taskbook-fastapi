"""
Module: app.dependencies.database

Purpose:
    Provide the request-scoped async database session dependency,
    including the commit/rollback unit-of-work lifecycle for the request.

Responsibilities:
    - Open one ``AsyncSession`` per request from
      ``app.database.session.async_session_factory``.
    - Commit the session if the request handler completes without
      raising, or roll it back if any exception propagates, so a
      request either fully succeeds or leaves no partial writes.
    - Always close the session at the end of the request.

Usage:
    from fastapi import Depends
    from app.dependencies.database import get_db

    @router.get("/example")
    async def example(session: AsyncSession = Depends(get_db)):
        ...

Example:
    >>> from app.dependencies.database import get_db
    >>> import inspect
    >>> inspect.isasyncgenfunction(get_db)
    True

Dependencies:
    - app.database.session.async_session_factory.

Notes:
    - Because FastAPI caches a dependency's result per request, every
      repository/service built via ``Depends(get_db)`` (directly or
      transitively through ``app.dependencies.providers``) shares the
      exact same session/transaction for that request.

Author:
    TODO: Assign author name <author@example.com>
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import async_session_factory


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield a request-scoped database session with commit/rollback semantics.

    Args:
        None.

    Yields:
        AsyncSession: The session to use for the duration of the request.

    Raises:
        Exception: Re-raises whatever exception the request handler
            raised, after rolling back the transaction.

    Example:
        >>> async for session in get_db():
        ...     ...
    """
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
