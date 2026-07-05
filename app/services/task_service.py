"""
Module: app.services.task_service

Purpose:
    Implement business logic for per-user task CRUD, including the
    filtered/searched/sorted/paginated listing operation.

Responsibilities:
    - Enforce ownership on every read/update/delete.
    - Validate that a task's ``category_id`` refers to a category owned
      by the same user, both on create and on update.
    - Apply partial updates from ``TaskUpdate`` without clobbering fields
      the client did not send.

Usage:
    from app.services.task_service import TaskService

    service = TaskService(task_repository, category_repository)
    task = await service.create_task(user_id, payload)

Example:
    >>> service = TaskService(task_repo, category_repo)
    >>> task = await service.create_task(user_id, TaskCreate(title="Write report", category_id=cat_id))

Dependencies:
    - app.repositories.task_repository.TaskRepository.
    - app.repositories.category_repository.CategoryRepository (only to
      validate ``category_id`` ownership).
    - app.exceptions.base: NotFoundException.

Notes:
    - ``update_task`` uses ``payload.model_dump(exclude_unset=True)`` so
      a client can send ``{"status": "completed"}`` without needing to
      resend every other field.

Author:
    TODO: Assign author name <author@example.com>
"""

from collections.abc import Sequence
from uuid import UUID

from app.exceptions.base import NotFoundException
from app.models.enums import TaskPriority, TaskStatus
from app.models.task import Task
from app.repositories.category_repository import CategoryRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.task import TaskCreate, TaskUpdate


class TaskService:
    """Business logic for creating, reading, updating, and deleting tasks.

    Usage example:
        >>> service = TaskService(task_repository, category_repository)
        >>> items, total = await service.list_tasks(user_id, page=1, page_size=20)
    """

    def __init__(
        self,
        task_repository: TaskRepository,
        category_repository: CategoryRepository,
    ) -> None:
        """Bind the service to the repositories it orchestrates.

        Args:
            task_repository (TaskRepository): Data access for tasks.
            category_repository (CategoryRepository): Data access for
                categories, used to validate ``category_id`` ownership.

        Returns:
            None.

        Raises:
            None.
        """
        self.task_repository = task_repository
        self.category_repository = category_repository

    async def _get_owned_category_or_raise(self, category_id: UUID, user_id: UUID) -> None:
        """Ensure a category exists and is owned by the given user.

        Args:
            category_id (UUID): The category id to validate.
            user_id (UUID): The id of the user who must own the category.

        Returns:
            None.

        Raises:
            NotFoundException: If the category does not exist or belongs
                to a different user.
        """
        category = await self.category_repository.get_by_id_for_user(category_id, user_id)
        if category is None:
            raise NotFoundException(message="Category not found.")

    async def create_task(self, user_id: UUID, payload: TaskCreate) -> Task:
        """Create a new task owned by the given user.

        Args:
            user_id (UUID): The id of the owning user.
            payload (TaskCreate): The validated task payload.

        Returns:
            Task: The newly created, persisted task.

        Raises:
            NotFoundException: If ``payload.category_id`` does not refer
                to a category owned by this user.

        Example:
            >>> task = await task_service.create_task(user_id, TaskCreate(title="Ship it", category_id=cat_id))
        """
        await self._get_owned_category_or_raise(payload.category_id, user_id)

        task = Task(
            title=payload.title,
            description=payload.description,
            category_id=payload.category_id,
            status=payload.status,
            priority=payload.priority,
            due_date=payload.due_date,
            user_id=user_id,
        )
        return await self.task_repository.add(task)

    async def list_tasks(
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
            user_id (UUID): The id of the owning user.
            status (TaskStatus | None): Optional status filter.
            priority (TaskPriority | None): Optional priority filter.
            category_id (UUID | None): Optional category filter.
            search (str | None): Optional case-insensitive title search.
            sort_by (str): The column to sort by.
            sort_order (str): "asc" or "desc".
            page (int): The 1-indexed page number.
            page_size (int): The number of items per page.

        Returns:
            tuple[Sequence[Task], int]: The page of matching tasks and
            the total matching count (pre-pagination).

        Raises:
            None.

        Example:
            >>> items, total = await task_service.list_tasks(user_id, status=TaskStatus.PENDING)
        """
        return await self.task_repository.list_for_user(
            user_id,
            status=status,
            priority=priority,
            category_id=category_id,
            search=search,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )

    async def get_task(self, task_id: UUID, user_id: UUID) -> Task:
        """Fetch a single task, enforcing ownership.

        Args:
            task_id (UUID): The task's primary key.
            user_id (UUID): The id of the user who must own the task.

        Returns:
            Task: The matching task.

        Raises:
            NotFoundException: If the task does not exist or is owned by
                a different user.

        Example:
            >>> task = await task_service.get_task(task_id, user_id)
        """
        task = await self.task_repository.get_by_id_for_user(task_id, user_id)
        if task is None:
            raise NotFoundException(message="Task not found.")
        return task

    async def update_task(self, task_id: UUID, user_id: UUID, payload: TaskUpdate) -> Task:
        """Partially update a task owned by the given user.

        Args:
            task_id (UUID): The task's primary key.
            user_id (UUID): The id of the user who must own the task.
            payload (TaskUpdate): The fields to update; unset fields are
                left unchanged.

        Returns:
            Task: The updated task.

        Raises:
            NotFoundException: If the task does not exist/is not owned by
                this user, or if a new ``category_id`` does not refer to
                a category owned by this user.

        Example:
            >>> task = await task_service.update_task(task_id, user_id, TaskUpdate(status=TaskStatus.COMPLETED))
        """
        task = await self.get_task(task_id, user_id)
        update_data = payload.model_dump(exclude_unset=True)

        new_category_id = update_data.get("category_id")
        if new_category_id is not None:
            await self._get_owned_category_or_raise(new_category_id, user_id)

        for field_name, value in update_data.items():
            setattr(task, field_name, value)

        return task

    async def delete_task(self, task_id: UUID, user_id: UUID) -> None:
        """Delete a task owned by the given user.

        Args:
            task_id (UUID): The task's primary key.
            user_id (UUID): The id of the user who must own the task.

        Returns:
            None.

        Raises:
            NotFoundException: If the task does not exist or is owned by
                a different user.

        Example:
            >>> await task_service.delete_task(task_id, user_id)
        """
        task = await self.get_task(task_id, user_id)
        await self.task_repository.delete(task)
