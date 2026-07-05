"""
Module: app.models.refresh_token

Purpose:
    Define the ``RefreshToken`` ORM model, which persists metadata about
    every issued JWT refresh token so it can be individually revoked
    (logout) or rotated (refresh), since JWTs themselves are stateless
    and cannot be "deleted" once issued.

Responsibilities:
    - Map the ``refresh_tokens`` table, storing the token's unique
      ``jti`` claim, owning user, expiry, and revocation flag.
    - Provide the persistence anchor that makes "Logout" and refresh
      token rotation actually effective, rather than purely relying on
      client-side token deletion.

Usage:
    from app.models.refresh_token import RefreshToken

    record = RefreshToken(user_id=user.id, jti=jti, expires_at=expires_at)

Example:
    >>> from app.models.refresh_token import RefreshToken
    >>> RefreshToken.__tablename__
    'refresh_tokens'

Dependencies:
    - app.database.base: Base, UUIDPrimaryKeyMixin, TimestampMixin.
    - app.models.user: the owning User.

Notes:
    - The raw JWT is never stored, only its ``jti`` (JWT ID) claim; this
      is sufficient to validate or revoke a specific token without
      keeping a copy of the signed credential in the database.

Author:
    TODO: Assign author name <author@example.com>
"""

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class RefreshToken(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Persisted metadata for one issued JWT refresh token.

    Purpose:
        Make refresh tokens revocable and rotatable despite JWTs being
        stateless by nature.

    Responsibilities:
        - Track whether a given ``jti`` has been revoked (logout) or
          consumed by rotation (issuing a new refresh token invalidates
          the old one).
        - Track expiry independently of the JWT's own ``exp`` claim, so
          revocation checks are a simple, indexed database lookup.

    Usage example:
        >>> token = RefreshToken(user_id=user.id, jti="...", expires_at=expires_at)
    """

    __tablename__ = "refresh_tokens"

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    jti: Mapped[str] = mapped_column(String(36), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped["User"] = relationship(back_populates="refresh_tokens")

    def __repr__(self) -> str:  # pragma: no cover - debugging aid only
        """Return a developer-friendly representation without the token value.

        Args:
            None.

        Returns:
            str: A representation safe to print/log (contains only the
            ``jti``, never the signed token).

        Raises:
            None.

        Example:
            >>> repr(RefreshToken(jti="abc-123", revoked=False))
            "<RefreshToken jti='abc-123' revoked=False>"
        """
        return f"<RefreshToken jti={self.jti!r} revoked={self.revoked!r}>"
