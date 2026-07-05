"""
Module: app.repositories.user_repository

Purpose:
    Encapsulate every SQL query needed to read/write ``User`` rows.

Responsibilities:
    - Provide lookup by email (used at registration and login) in
      addition to the generic ``get_by_id`` inherited from
      ``BaseRepository``.

Usage:
    from app.repositories.user_repository import UserRepository

    repo = UserRepository(session)
    user = await repo.get_by_email("alice@example.com")

Example:
    >>> repo = UserRepository(session)
    >>> user = await repo.get_by_email("alice@example.com")

Dependencies:
    - app.repositories.base.BaseRepository.
    - app.models.user.User.

Notes:
    - Email lookups are case-sensitive at the database level today
      because the column has no ``lower()`` index; if case-insensitive
      login is required later, add a functional index and normalize in
      ``add``/``get_by_email`` together.

Author:
    TODO: Assign author name <author@example.com>
"""

from sqlalchemy import select

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Data-access methods for the ``users`` table.

    Usage example:
        >>> repo = UserRepository(session)
        >>> await repo.get_by_email("alice@example.com")
    """

    model = User

    async def get_by_email(self, email: str) -> User | None:
        """Fetch a user by their unique email address.

        Args:
            email (str): The email address to look up.

        Returns:
            User | None: The matching user, or None if no account is
            registered with that email.

        Raises:
            None.

        Example:
            >>> user = await user_repository.get_by_email("alice@example.com")
        """
        stmt = select(User).where(User.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
