"""
Module: app.repositories.task_repository

Purpose:
    Encapsulate every SQL query needed to read/write ``Task`` rows,
    always scoped to the owning user, including the filtered, searched,
    sorted, and paginated listing query the task list endpoint relies on.

Responsibilities:
    - Provide ownership-scoped single-row lookups.
    - Provide a combined filter/search/sort/paginate query for the task
      list endpoint, returning both the page of results and the total
      matching count in one method.
    - Provide a category-usage count, used by the category service to
      block deletion of a category that still has tasks filed under it.

Usage:
    from app.repositories.task_repository import TaskRepository

    repo = TaskRepository(session)
    items, total = await repo.list_for_user(user_id, page=1, page_size=20)

Example:
    >>> repo = TaskRepository(session)
    >>> items, total = await repo.list_for_user(user_id)

Dependencies:
    - app.repositories.base.BaseRepository.
    - app.models.task.Task.
    - app.models.enums: TaskStatus, TaskPriority.

Notes:
    - ``sort_by`` is restricted, at the schema/router layer, to a fixed
      whitelist of column names before it ever reaches this repository;
      ``getattr(Task, sort_by, Task.created_at)`` here is a defensive
      second layer, not the primary guard against arbitrary attribute
      access.

Author:
    TODO: Assign author name <author@example.com>
"""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import asc, desc, func, select

from app.models.enums import TaskPriority, TaskStatus
from app.models.task import Task
from app.repositories.base import BaseRepository


class TaskRepository(BaseRepository[Task]):
    """Data-access methods for the ``tasks`` table.

    Usage example:
        >>> repo = TaskRepository(session)
        >>> items, total = await repo.list_for_user(user_id, status=TaskStatus.PENDING)
    """

    model = Task

    async def get_by_id_for_user(self, task_id: UUID, user_id: UUID) -> Task | None:
        """Fetch a task by id, only if it is owned by the given user.

        Args:
            task_id (UUID): The task's primary key.
            user_id (UUID): The id of the user who must own the task.

        Returns:
            Task | None: The matching task, or None if it does not exist
            or belongs to a different user.

        Raises:
            None.

        Example:
            >>> task = await task_repository.get_by_id_for_user(task_id, user_id)
        """
        stmt = select(Task).where(Task.id == task_id, Task.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        user_id: UUID,
        *,
        status: TaskStatus | None = None,
        priority: TaskPriority | None = None,
        category_id: UUID | None = None,
        search: str | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[Sequence[Task], int]:
        """List a user's tasks with optional filtering, search, sort, and pagination.

        Args:
            user_id (UUID): The id of the owning user; every result is
                scoped to this user.
            status (TaskStatus | None): If given, only tasks with this
                status are returned.
            priority (TaskPriority | None): If given, only tasks with
                this priority are returned.
            category_id (UUID | None): If given, only tasks filed under
                this category are returned.
            search (str | None): If given, a case-insensitive substring
                match against the task title.
            sort_by (str): The ``Task`` column name to sort by (e.g.
                "created_at", "due_date", "title", "priority", "status").
            sort_order (str): Either "asc" or "desc".
            page (int): The 1-indexed page number.
            page_size (int): The number of items per page.

        Returns:
            tuple[Sequence[Task], int]: The page of matching tasks, and
            the total count of tasks matching the filters (ignoring
            pagination), used to compute ``PaginationMeta``.

        Raises:
            None.

        Example:
            >>> items, total = await task_repository.list_for_user(
            ...     user_id, status=TaskStatus.PENDING, page=1, page_size=10
            ... )
        """
        filters = [Task.user_id == user_id]
        if status is not None:
            filters.append(Task.status == status)
        if priority is not None:
            filters.append(Task.priority == priority)
        if category_id is not None:
            filters.append(Task.category_id == category_id)
        if search:
            filters.append(Task.title.ilike(f"%{search}%"))

        count_stmt = select(func.count()).select_from(Task).where(*filters)
        total = (await self.session.execute(count_stmt)).scalar_one()

        sort_column = getattr(Task, sort_by, Task.created_at)
        order_fn = asc if sort_order == "asc" else desc
        list_stmt = (
            select(Task)
            .where(*filters)
            .order_by(order_fn(sort_column))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.session.execute(list_stmt)
        items = result.scalars().all()
        return items, total

    async def count_by_category(self, category_id: UUID) -> int:
        """Count how many tasks reference a given category.

        Args:
            category_id (UUID): The category's primary key.

        Returns:
            int: The number of tasks filed under this category.

        Raises:
            None.

        Example:
            >>> count = await task_repository.count_by_category(category_id)
        """
        stmt = select(func.count()).select_from(Task).where(Task.category_id == category_id)
        result = await self.session.execute(stmt)
        return result.scalar_one()
