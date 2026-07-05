"""
Module: app.models.user

Purpose:
    Define the ``User`` ORM model: the account a person authenticates as
    and the owner of all tasks, categories, and refresh tokens.

Responsibilities:
    - Map the ``users`` table, storing the bcrypt password hash (never
      the plaintext password).
    - Declare the ownership relationships to tasks, categories, and
      refresh tokens, all cascade-deleted with the user.

Usage:
    from app.models.user import User

    user = User(email="alice@example.com", hashed_password=hash_password("..."))

Example:
    >>> from app.models.user import User
    >>> User.__tablename__
    'users'

Dependencies:
    - app.database.base: Base, UUIDPrimaryKeyMixin, TimestampMixin.

Notes:
    - ``hashed_password`` must never be included in any Pydantic response
      schema; see ``app.schemas.user.UserResponse`` which deliberately
      omits it.

Author:
    TODO: Assign author name <author@example.com>
"""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.refresh_token import RefreshToken
    from app.models.task import Task


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A registered account that owns tasks, categories, and sessions.

    Purpose:
        Represent an authenticated principal in the system.

    Responsibilities:
        - Store login credentials (email + bcrypt hash) and profile data.
        - Own every task, category, and refresh token created under this
          account, enforced via foreign keys with cascade delete.

    Usage example:
        >>> user = User(email="alice@example.com", hashed_password="...", full_name="Alice")
    """

    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    tasks: Mapped[list["Task"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    categories: Mapped[list["Category"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        """Return a developer-friendly representation without the password hash.

        Args:
            None.

        Returns:
            str: A representation safe to print/log.

        Raises:
            None.

        Example:
            >>> repr(User(email="alice@example.com"))
            "<User id=None email='alice@example.com'>"
        """
        return f"<User id={self.id!r} email={self.email!r}>"
