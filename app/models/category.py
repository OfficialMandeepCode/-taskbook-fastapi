"""
Module: app.models.category

Purpose:
    Define the ``Category`` ORM model that tasks are grouped under.
    Categories are owned per-user: each user manages their own category
    list, mirroring the ownership model used for tasks.

Responsibilities:
    - Map the ``categories`` table with a per-owner unique name
      constraint (a single user cannot have two categories with the same
      name, but two different users can each have a "Work" category).
    - Declare the relationship back to the owning user and forward to the
      tasks filed under this category.

Usage:
    from app.models.category import Category

    category = Category(name="Work", user_id=current_user.id)

Example:
    >>> from app.models.category import Category
    >>> Category.__tablename__
    'categories'

Dependencies:
    - app.database.base: Base, UUIDPrimaryKeyMixin, TimestampMixin.
    - app.models.user: the owning User.

Notes:
    - Deleting a category is blocked by the service layer if tasks still
      reference it (see ``app.services.category_service``); the foreign
      key itself uses ``RESTRICT``-like application-level enforcement
      rather than a cascading delete, to avoid silently orphaning or
      deleting a user's tasks.

Author:
    TODO: Assign author name <author@example.com>
"""

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.task import Task
    from app.models.user import User


class Category(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A user-owned grouping label that tasks are filed under.

    Purpose:
        Let each user organize their tasks into named buckets (e.g.
        "Work", "Personal").

    Responsibilities:
        - Enforce that category names are unique per owning user.
        - Track every task filed under this category.

    Usage example:
        >>> category = Category(name="Work", user_id=owner_id)
    """

    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_category_user_name"),)

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    user: Mapped["User"] = relationship(back_populates="categories")
    tasks: Mapped[list["Task"]] = relationship(back_populates="category")

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        """Return a developer-friendly representation of the category.

        Args:
            None.

        Returns:
            str: A representation safe to print/log.

        Raises:
            None.

        Example:
            >>> repr(Category(name="Work"))
            "<Category id=None name='Work'>"
        """
        return f"<Category id={self.id!r} name={self.name!r}>"
