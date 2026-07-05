"""
Module: app.repositories.base

Purpose:
    Provide a small generic base class implementing the CRUD operations
    every concrete repository needs (get by id, add, delete), so each
    repository only has to implement its own domain-specific queries.

Responsibilities:
    - Hold the ``AsyncSession`` for the current unit of work.
    - Implement ``get_by_id``, ``add``, and ``delete`` generically over
      any mapped model.

Usage:
    from app.repositories.base import BaseRepository
    from app.models.task import Task

    class TaskRepository(BaseRepository[Task]):
        model = Task

Example:
    >>> class ExampleRepository(BaseRepository[SomeModel]):
    ...     model = SomeModel

Dependencies:
    - SQLAlchemy 2.x async session.
    - app.database.base.Base: the declarative base every model inherits from.

Notes:
    - ``add``/``delete`` call ``session.flush()`` (not ``commit()``) so
      the generated primary key / cascading effects are visible within
      the current transaction without ending it; the owning request
      decides when to commit.

Author:
    TODO: Assign author name <author@example.com>
"""

from typing import Generic, TypeVar
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """Generic CRUD primitives shared by every concrete repository.

    Purpose:
        Avoid re-implementing "get by id" / "insert" / "delete" in every
        repository subclass.

    Responsibilities:
        - Provide ``get_by_id``, ``add``, and ``delete`` for the model
          declared on the subclass via the ``model`` class attribute.

    Usage example:
        >>> class TaskRepository(BaseRepository[Task]):
        ...     model = Task
        >>> repo = TaskRepository(session)
    """

    model: type[ModelType]

    def __init__(self, session: AsyncSession) -> None:
        """Bind the repository to a request-scoped database session.

        Args:
            session (AsyncSession): The active async SQLAlchemy session
                for the current request/unit of work.

        Returns:
            None.

        Raises:
            None.
        """
        self.session = session

    async def get_by_id(self, entity_id: UUID) -> ModelType | None:
        """Fetch a single row by its primary key.

        Args:
            entity_id (UUID): The primary key to look up.

        Returns:
            ModelType | None: The matching row, or None if no row exists
            with that id.

        Raises:
            None.

        Example:
            >>> task = await task_repository.get_by_id(task_id)
        """
        return await self.session.get(self.model, entity_id)

    async def add(self, instance: ModelType) -> ModelType:
        """Add a new instance to the session and flush it.

        Args:
            instance (ModelType): The unsaved ORM instance to persist.

        Returns:
            ModelType: The same instance, with its generated primary key
            and server-side defaults populated after the flush.

        Raises:
            None.

        Example:
            >>> task = await task_repository.add(Task(title="Write report"))
        """
        self.session.add(instance)
        await self.session.flush()
        return instance

    async def delete(self, instance: ModelType) -> None:
        """Delete an existing instance and flush the change.

        Args:
            instance (ModelType): The persisted ORM instance to remove.

        Returns:
            None.

        Raises:
            None.

        Example:
            >>> await task_repository.delete(task)
        """
        await self.session.delete(instance)
        await self.session.flush()
