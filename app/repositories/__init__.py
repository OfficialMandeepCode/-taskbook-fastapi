"""
Module: app.repositories

Purpose:
    Package containing the data-access layer: one repository per
    aggregate root, each wrapping raw SQLAlchemy queries behind a small,
    intention-revealing method surface.

Responsibilities:
    - Be the ONLY layer that constructs SQLAlchemy ``select``/``update``
      statements and executes them against an ``AsyncSession``.
    - Stay free of business rules (uniqueness checks, ownership
      decisions, password hashing); those belong in ``app.services``.

Usage:
    from app.repositories.task_repository import TaskRepository

    repo = TaskRepository(session)
    task = await repo.get_by_id_for_user(task_id, user_id)

Example:
    >>> from app.repositories.base import BaseRepository
    >>> issubclass(BaseRepository, object)
    True

Dependencies:
    - SQLAlchemy 2.x async session/select API.
    - app.models: the ORM models each repository wraps.

Notes:
    - Repositories never call ``session.commit()``; the request-scoped
      unit of work (commit/rollback) is owned by
      ``app.dependencies.database.get_db``, so a single request that
      touches multiple repositories still commits atomically.

Author:
    TODO: Assign author name <author@example.com>
"""
