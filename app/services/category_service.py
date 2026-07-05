"""
Module: app.services.category_service

Purpose:
    Implement business logic for per-user category CRUD.

Responsibilities:
    - Enforce that category names are unique within a single user's
      account (case-sensitive), both on create and on rename.
    - Enforce ownership on every read/update/delete.
    - Prevent deleting a category that still has tasks filed under it.

Usage:
    from app.services.category_service import CategoryService

    service = CategoryService(category_repository, task_repository)
    category = await service.create_category(user_id, payload)

Example:
    >>> service = CategoryService(category_repo, task_repo)
    >>> category = await service.create_category(user_id, CategoryCreate(name="Work"))

Dependencies:
    - app.repositories.category_repository.CategoryRepository.
    - app.repositories.task_repository.TaskRepository (only for the
      task-count check on delete).
    - app.exceptions.base: NotFoundException, DuplicateEntryException,
      BusinessRuleViolationException.

Notes:
    - Deletion is blocked (422 business rule violation) rather than
      cascading, so removing a category can never silently delete a
      user's tasks; the user must first reassign or delete those tasks.

Author:
    TODO: Assign author name <author@example.com>
"""

from collections.abc import Sequence
from uuid import UUID

from app.exceptions.base import (
    BusinessRuleViolationException,
    DuplicateEntryException,
    NotFoundException,
)
from app.models.category import Category
from app.repositories.category_repository import CategoryRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.category import CategoryCreate, CategoryUpdate


class CategoryService:
    """Business logic for creating, reading, updating, and deleting categories.

    Usage example:
        >>> service = CategoryService(category_repository, task_repository)
        >>> categories = await service.list_categories(user_id)
    """

    def __init__(
        self,
        category_repository: CategoryRepository,
        task_repository: TaskRepository,
    ) -> None:
        """Bind the service to the repositories it orchestrates.

        Args:
            category_repository (CategoryRepository): Data access for
                categories.
            task_repository (TaskRepository): Data access for tasks,
                used only to check whether a category is still in use.

        Returns:
            None.

        Raises:
            None.
        """
        self.category_repository = category_repository
        self.task_repository = task_repository

    async def create_category(self, user_id: UUID, payload: CategoryCreate) -> Category:
        """Create a new category owned by the given user.

        Args:
            user_id (UUID): The id of the owning user.
            payload (CategoryCreate): The validated category payload.

        Returns:
            Category: The newly created, persisted category.

        Raises:
            DuplicateEntryException: If the user already has a category
                with this name.

        Example:
            >>> category = await category_service.create_category(user_id, CategoryCreate(name="Work"))
        """
        existing = await self.category_repository.get_by_name_for_user(payload.name, user_id)
        if existing is not None:
            raise DuplicateEntryException(message=f"Category '{payload.name}' already exists.")
        category = Category(name=payload.name, user_id=user_id)
        return await self.category_repository.add(category)

    async def list_categories(self, user_id: UUID) -> Sequence[Category]:
        """List every category owned by the given user.

        Args:
            user_id (UUID): The id of the owning user.

        Returns:
            Sequence[Category]: All categories owned by the user, sorted
            by name.

        Raises:
            None.

        Example:
            >>> categories = await category_service.list_categories(user_id)
        """
        return await self.category_repository.list_for_user(user_id)

    async def get_category(self, category_id: UUID, user_id: UUID) -> Category:
        """Fetch a single category, enforcing ownership.

        Args:
            category_id (UUID): The category's primary key.
            user_id (UUID): The id of the user who must own the category.

        Returns:
            Category: The matching category.

        Raises:
            NotFoundException: If the category does not exist or is
                owned by a different user.

        Example:
            >>> category = await category_service.get_category(category_id, user_id)
        """
        category = await self.category_repository.get_by_id_for_user(category_id, user_id)
        if category is None:
            raise NotFoundException(message="Category not found.")
        return category

    async def update_category(
        self, category_id: UUID, user_id: UUID, payload: CategoryUpdate
    ) -> Category:
        """Partially update a category owned by the given user.

        Args:
            category_id (UUID): The category's primary key.
            user_id (UUID): The id of the user who must own the category.
            payload (CategoryUpdate): The fields to update; unset fields
                are left unchanged.

        Returns:
            Category: The updated category.

        Raises:
            NotFoundException: If the category does not exist or is
                owned by a different user.
            DuplicateEntryException: If renaming would collide with
                another category already owned by this user.

        Example:
            >>> category = await category_service.update_category(
            ...     category_id, user_id, CategoryUpdate(name="Personal")
            ... )
        """
        category = await self.get_category(category_id, user_id)
        update_data = payload.model_dump(exclude_unset=True)

        new_name = update_data.get("name")
        if new_name is not None and new_name != category.name:
            existing = await self.category_repository.get_by_name_for_user(new_name, user_id)
            if existing is not None:
                raise DuplicateEntryException(message=f"Category '{new_name}' already exists.")
            category.name = new_name

        return category

    async def delete_category(self, category_id: UUID, user_id: UUID) -> None:
        """Delete a category owned by the given user.

        Args:
            category_id (UUID): The category's primary key.
            user_id (UUID): The id of the user who must own the category.

        Returns:
            None.

        Raises:
            NotFoundException: If the category does not exist or is
                owned by a different user.
            BusinessRuleViolationException: If one or more tasks are
                still filed under this category.

        Example:
            >>> await category_service.delete_category(category_id, user_id)
        """
        category = await self.get_category(category_id, user_id)
        task_count = await self.task_repository.count_by_category(category_id)
        if task_count > 0:
            raise BusinessRuleViolationException(
                message="Cannot delete a category that still has tasks assigned to it. "
                "Reassign or delete those tasks first."
            )
        await self.category_repository.delete(category)
