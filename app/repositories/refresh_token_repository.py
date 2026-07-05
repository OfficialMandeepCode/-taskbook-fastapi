"""
Module: app.repositories.refresh_token_repository

Purpose:
    Encapsulate every SQL query needed to read/write ``RefreshToken``
    rows, which is what makes JWT refresh tokens revocable and rotatable.

Responsibilities:
    - Look up a refresh token record by its JWT ``jti`` claim.
    - Revoke a single token (logout) or every token for a user (e.g.
      "log out everywhere", used defensively on password change).

Usage:
    from app.repositories.refresh_token_repository import RefreshTokenRepository

    repo = RefreshTokenRepository(session)
    record = await repo.get_by_jti(jti)

Example:
    >>> repo = RefreshTokenRepository(session)
    >>> record = await repo.get_by_jti(jti)

Dependencies:
    - app.repositories.base.BaseRepository.
    - app.models.refresh_token.RefreshToken.

Notes:
    - ``revoke_all_for_user`` is a bulk ``UPDATE`` (not a loop of ORM
      updates) so revoking many sessions at once stays a single
      round-trip to the database.

Author:
    TODO: Assign author name <author@example.com>
"""

from uuid import UUID

from sqlalchemy import select, update

from app.models.refresh_token import RefreshToken
from app.repositories.base import BaseRepository


class RefreshTokenRepository(BaseRepository[RefreshToken]):
    """Data-access methods for the ``refresh_tokens`` table.

    Usage example:
        >>> repo = RefreshTokenRepository(session)
        >>> await repo.get_by_jti(jti)
    """

    model = RefreshToken

    async def get_by_jti(self, jti: str) -> RefreshToken | None:
        """Fetch a refresh token record by its JWT ``jti`` claim.

        Args:
            jti (str): The unique token id embedded in the refresh JWT.

        Returns:
            RefreshToken | None: The matching record, or None if no
            refresh token with that ``jti`` was ever issued.

        Raises:
            None.

        Example:
            >>> record = await refresh_token_repository.get_by_jti(jti)
        """
        stmt = select(RefreshToken).where(RefreshToken.jti == jti)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def revoke(self, token: RefreshToken) -> None:
        """Mark a single refresh token as revoked.

        Args:
            token (RefreshToken): The token record to revoke.

        Returns:
            None.

        Raises:
            None.

        Example:
            >>> await refresh_token_repository.revoke(record)
        """
        token.revoked = True
        await self.session.flush()

    async def revoke_all_for_user(self, user_id: UUID) -> None:
        """Revoke every currently-active refresh token for a user.

        Args:
            user_id (UUID): The id of the user whose sessions should all
                be invalidated.

        Returns:
            None.

        Raises:
            None.

        Example:
            >>> await refresh_token_repository.revoke_all_for_user(user_id)
        """
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked.is_(False))
            .values(revoked=True)
        )
        await self.session.execute(stmt)
