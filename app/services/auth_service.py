"""
Module: app.services.auth_service

Purpose:
    Implement the authentication business logic: registration,
    credential verification, JWT issuance, refresh-token rotation, and
    logout.

Responsibilities:
    - Enforce that email addresses are unique at registration.
    - Verify credentials on login without leaking whether the email or
      the password was the incorrect part (a single generic message).
    - Issue an access/refresh token pair and persist the refresh token's
      metadata so it can later be revoked or rotated.
    - Rotate refresh tokens on use (the old token is revoked the moment
      a new pair is issued from it), limiting the blast radius of a
      leaked refresh token.

Usage:
    from app.services.auth_service import AuthService

    service = AuthService(user_repository, refresh_token_repository)
    user = await service.register(payload)
    tokens = await service.issue_tokens(user)

Example:
    >>> service = AuthService(user_repo, refresh_token_repo)
    >>> user = await service.authenticate("alice@example.com", "Str0ngPass!")

Dependencies:
    - app.repositories.user_repository.UserRepository.
    - app.repositories.refresh_token_repository.RefreshTokenRepository.
    - app.core.security: password hashing/verification, JWT creation/decoding.
    - app.exceptions.base: AuthenticationException, DuplicateEntryException.

Notes:
    - "Invalid email or password" is used for both a nonexistent email
      and a wrong password, and for a deactivated account, to avoid
      leaking account existence to unauthenticated callers.

Author:
    TODO: Assign author name <author@example.com>
"""

from app.core.config import get_settings
from app.core.security import (
    TokenType,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.exceptions.base import AuthenticationException, DuplicateEntryException
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import TokenResponse
from app.schemas.user import UserCreate
from app.utils.datetime_utils import ensure_utc, utc_now


class AuthService:
    """Business logic for registration, login, token refresh, and logout.

    Usage example:
        >>> service = AuthService(user_repository, refresh_token_repository)
        >>> user = await service.register(UserCreate(email="a@b.com", password="Str0ngPass!"))
    """

    def __init__(
        self,
        user_repository: UserRepository,
        refresh_token_repository: RefreshTokenRepository,
    ) -> None:
        """Bind the service to the repositories it orchestrates.

        Args:
            user_repository (UserRepository): Data access for users.
            refresh_token_repository (RefreshTokenRepository): Data
                access for refresh token records.

        Returns:
            None.

        Raises:
            None.
        """
        self.user_repository = user_repository
        self.refresh_token_repository = refresh_token_repository

    async def register(self, payload: UserCreate) -> User:
        """Register a new user account.

        Args:
            payload (UserCreate): The validated registration payload.

        Returns:
            User: The newly created, persisted user.

        Raises:
            DuplicateEntryException: If an account already exists with
                the given email.

        Example:
            >>> user = await auth_service.register(UserCreate(email="a@b.com", password="Str0ngPass!"))
        """
        existing_user = await self.user_repository.get_by_email(payload.email)
        if existing_user is not None:
            raise DuplicateEntryException(message="A user with this email already exists.")

        user = User(
            email=payload.email,
            hashed_password=hash_password(payload.password),
            full_name=payload.full_name,
        )
        return await self.user_repository.add(user)

    async def authenticate(self, email: str, password: str) -> User:
        """Verify login credentials and return the matching active user.

        Args:
            email (str): The email address supplied at login.
            password (str): The plaintext password supplied at login.

        Returns:
            User: The authenticated, active user.

        Raises:
            AuthenticationException: If the email is unknown, the
                password does not match, or the account is deactivated.

        Example:
            >>> user = await auth_service.authenticate("alice@example.com", "Str0ngPass!")
        """
        user = await self.user_repository.get_by_email(email)
        if user is None or not verify_password(password, user.hashed_password):
            raise AuthenticationException(message="Invalid email or password.")
        if not user.is_active:
            raise AuthenticationException(message="Invalid email or password.")
        return user

    async def issue_tokens(self, user: User) -> TokenResponse:
        """Issue a new access/refresh token pair for a user.

        Args:
            user (User): The user to issue tokens for.

        Returns:
            TokenResponse: The access token, refresh token, and access
            token expiry (in seconds).

        Raises:
            None.

        Example:
            >>> tokens = await auth_service.issue_tokens(user)
        """
        settings = get_settings()
        access_token = create_access_token(subject=str(user.id))
        refresh_token, jti, expires_at = create_refresh_token(subject=str(user.id))

        await self.refresh_token_repository.add(
            RefreshToken(user_id=user.id, jti=jti, expires_at=expires_at)
        )

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.jwt_access_token_expire_minutes * 60,
        )

    async def refresh_access_token(self, refresh_token: str) -> TokenResponse:
        """Exchange a valid, unrevoked refresh token for a new token pair.

        Args:
            refresh_token (str): The refresh token presented by the
                client.

        Returns:
            TokenResponse: A newly issued access/refresh token pair. The
            presented refresh token is revoked as part of this call
            (rotation), so it cannot be reused.

        Raises:
            AuthenticationException: If the token is malformed, expired,
                not of type "refresh", unknown, already revoked, or
                belongs to a deactivated account.

        Example:
            >>> tokens = await auth_service.refresh_access_token(refresh_token)
        """
        payload = decode_token(refresh_token, expected_type=TokenType.REFRESH)
        record = await self.refresh_token_repository.get_by_jti(payload["jti"])

        if record is None or record.revoked:
            raise AuthenticationException(message="Refresh token has been revoked or is invalid.")
        if ensure_utc(record.expires_at) < utc_now():
            raise AuthenticationException(message="Refresh token has expired.")

        user = await self.user_repository.get_by_id(record.user_id)
        if user is None or not user.is_active:
            raise AuthenticationException(message="Account is no longer active.")

        await self.refresh_token_repository.revoke(record)
        return await self.issue_tokens(user)

    async def logout(self, refresh_token: str) -> None:
        """Revoke a refresh token, ending the session it belongs to.

        Args:
            refresh_token (str): The refresh token to revoke.

        Returns:
            None.

        Raises:
            AuthenticationException: If the token is malformed, expired,
                or not of type "refresh". Logging out a token that is
                cryptographically valid but already revoked is treated
                as a no-op rather than an error.

        Example:
            >>> await auth_service.logout(refresh_token)
        """
        payload = decode_token(refresh_token, expected_type=TokenType.REFRESH)
        record = await self.refresh_token_repository.get_by_jti(payload["jti"])
        if record is not None and not record.revoked:
            await self.refresh_token_repository.revoke(record)
