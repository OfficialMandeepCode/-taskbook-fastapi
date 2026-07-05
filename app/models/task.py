"""
Module: app.models.task

Purpose:
    Define the ``Task`` ORM model: the central entity of the application,
    owned by a single user and filed under a single category.

Responsibilities:
    - Map the ``tasks`` table with title, description, status, priority,
      due date, and the audit timestamps inherited from
      ``TimestampMixin``.
    - Enforce ownership (``user_id``) and categorization
      (``category_id``) via foreign keys.

Usage:
    from app.models.task import Task
    from app.models.enums import TaskStatus, TaskPriority

    task = Task(
        title="Write quarterly report",
        user_id=current_user.id,
        category_id=work_category.id,
        status=TaskStatus.PENDING,
        priority=TaskPriority.HIGH,
    )

Example:
    >>> from app.models.task import Task
    >>> Task.__tablename__
    'tasks'

Dependencies:
    - app.database.base: Base, UUIDPrimaryKeyMixin, TimestampMixin.
    - app.models.enums: TaskStatus, TaskPriority.
    - app.models.user, app.models.category: owning/related entities.

Notes:
    - ``status``/``priority`` are stored via SQLAlchemy's ``Enum`` type,
      which renders as a native enum on PostgreSQL and a CHECK-constrained
      VARCHAR on databases without native enum support (e.g. the SQLite
      backend used in the test suite).
    - ``values_callable`` forces SQLAlchemy to persist each member's
      ``.value`` (e.g. "pending") instead of its default of persisting
      the member's ``.name`` (e.g. "PENDING"). Without it, inserts fail
      against the Postgres enum type created by the Alembic migration,
      whose labels are lowercase to match the public API's JSON values.
    - An index on ``(user_id, status)`` and ``(user_id, priority)`` isn't
      declared explicitly because the composite filtering the API exposes
      (status/priority/category, always scoped by ``user_id``) is
      adequately served by the individual foreign key/column indexes at
      this project's expected scale; revisit with ``EXPLAIN ANALYZE`` if
      task volume per user grows large.

Author:
    TODO: Assign author name <author@example.com>
"""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.enums import TaskPriority, TaskStatus

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.user import User


class Task(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A unit of work owned by a user and filed under a category.

    Purpose:
        Represent the core to-do item the entire API exists to manage.

    Responsibilities:
        - Hold the task's descriptive fields, lifecycle status, and
          priority.
        - Track which user owns it and which category it belongs to.

    Usage example:
        >>> task = Task(title="Ship release", user_id=owner_id, category_id=cat_id)
    """

    __tablename__ = "tasks"

    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[TaskStatus] = mapped_column(
        SAEnum(
            TaskStatus,
            name="task_status",
            native_enum=True,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=TaskStatus.PENDING,
        nullable=False,
        index=True,
    )
    priority: Mapped[TaskPriority] = mapped_column(
        SAEnum(
            TaskPriority,
            name="task_priority",
            native_enum=True,
            validate_strings=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=TaskPriority.MEDIUM,
        nullable=False,
        index=True,
    )
    due_date: Mapped[datetime | None] = mapped_column(nullable=True)

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category_id: Mapped[UUID] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    user: Mapped["User"] = relationship(back_populates="tasks")
    category: Mapped["Category"] = relationship(back_populates="tasks")

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        """Return a developer-friendly representation of the task.

        Args:
            None.

        Returns:
            str: A representation safe to print/log.

        Raises:
            None.

        Example:
            >>> repr(Task(title="Ship release"))
            "<Task id=None title='Ship release' status=None>"
        """
        return f"<Task id={self.id!r} title={self.title!r} status={self.status!r}>"
