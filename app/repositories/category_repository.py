"""
Module: app.repositories.category_repository

Purpose:
    Encapsulate every SQL query needed to read/write ``Category`` rows,
    always scoped to the owning user.

Responsibilities:
    - Provide ownership-scoped lookups (by id, by name) so a user can
      never retrieve another user's category by guessing its id.
    - List every category owned by a user, ordered by name.

Usage:
    from app.repositories.category_repository import CategoryRepository

    repo = CategoryRepository(session)
    categories = await repo.list_for_user(user_id)

Example:
    >>> repo = CategoryRepository(session)
    >>> categories = await repo.list_for_user(user_id)

Dependencies:
    - app.repositories.base.BaseRepository.
    - app.models.category.Category.

Notes:
    - Every query method here takes ``user_id`` explicitly rather than
      relying on a caller to filter results afterward; this makes it
      structurally impossible for a service to forget the ownership
      check.

Author:
    TODO: Assign author name <author@example.com>
"""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select

from app.models.category import Category
from app.repositories.base import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    """Data-access methods for the ``categories`` table.

    Usage example:
        >>> repo = CategoryRepository(session)
        >>> await repo.list_for_user(user_id)
    """

    model = Category

    async def get_by_id_for_user(self, category_id: UUID, user_id: UUID) -> Category | None:
        """Fetch a category by id, only if it is owned by the given user.

        Args:
            category_id (UUID): The category's primary key.
            user_id (UUID): The id of the user who must own the category.

        Returns:
            Category | None: The matching category, or None if it does
            not exist or belongs to a different user.

        Raises:
            None.

        Example:
            >>> category = await category_repository.get_by_id_for_user(category_id, user_id)
        """
        stmt = select(Category).where(Category.id == category_id, Category.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_name_for_user(self, name: str, user_id: UUID) -> Category | None:
        """Fetch a category by its (per-user unique) name.

        Args:
            name (str): The category name to look up.
            user_id (UUID): The id of the owning user.

        Returns:
            Category | None: The matching category, or None if this user
            has no category with that name.

        Raises:
            None.

        Example:
            >>> existing = await category_repository.get_by_name_for_user("Work", user_id)
        """
        stmt = select(Category).where(Category.name == name, Category.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_user(self, user_id: UUID) -> Sequence[Category]:
        """List every category owned by a user, ordered by name.

        Args:
            user_id (UUID): The id of the owning user.

        Returns:
            Sequence[Category]: All categories owned by the user.

        Raises:
            None.

        Example:
            >>> categories = await category_repository.list_for_user(user_id)
        """
        stmt = select(Category).where(Category.user_id == user_id).order_by(Category.name)
        result = await self.session.execute(stmt)
        return result.scalars().all()
