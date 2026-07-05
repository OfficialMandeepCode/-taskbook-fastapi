"""
Module: app.services.user_service

Purpose:
    Implement business logic for the authenticated user's own profile:
    fetching it and changing the account password.

Responsibilities:
    - Verify the current password before allowing it to be changed.
    - Revoke every existing refresh token when the password changes, so
      any other logged-in session (or a leaked refresh token) is
      invalidated immediately.

Usage:
    from app.services.user_service import UserService

    service = UserService(user_repository, refresh_token_repository)
    await service.change_password(current_user, payload)

Example:
    >>> service = UserService(user_repo, refresh_token_repo)
    >>> await service.change_password(user, ChangePasswordRequest(...))

Dependencies:
    - app.repositories.user_repository.UserRepository.
    - app.repositories.refresh_token_repository.RefreshTokenRepository.
    - app.core.security: password hashing/verification.
    - app.exceptions.base: AuthenticationException.

Notes:
    - "Get Current User Profile" needs no repository call beyond what the
      ``get_current_user`` dependency already did; ``get_profile`` exists
      as a thin pass-through so the router still calls a service method
      rather than shaping a response itself.

Author:
    TODO: Assign author name <author@example.com>
"""

from app.core.security import hash_password, verify_password
from app.exceptions.base import AuthenticationException
from app.models.user import User
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.user import ChangePasswordRequest


class UserService:
    """Business logic for the authenticated user's profile and password.

    Usage example:
        >>> service = UserService(user_repository, refresh_token_repository)
        >>> profile = service.get_profile(current_user)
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
                access for refresh token records, used to revoke
                sessions on password change.

        Returns:
            None.

        Raises:
            None.
        """
        self.user_repository = user_repository
        self.refresh_token_repository = refresh_token_repository

    def get_profile(self, current_user: User) -> User:
        """Return the profile of the currently authenticated user.

        Args:
            current_user (User): The user resolved by the authentication
                dependency for this request.

        Returns:
            User: The same user instance, returned via the service layer
            for architectural consistency with every other endpoint.

        Raises:
            None.

        Example:
            >>> profile = user_service.get_profile(current_user)
        """
        return current_user

    async def change_password(self, current_user: User, payload: ChangePasswordRequest) -> None:
        """Change the authenticated user's password.

        Args:
            current_user (User): The authenticated user requesting the
                change.
            payload (ChangePasswordRequest): The current and new
                passwords.

        Returns:
            None.

        Raises:
            AuthenticationException: If ``current_password`` does not
                match the stored password hash.

        Example:
            >>> await user_service.change_password(current_user, payload)
        """
        if not verify_password(payload.current_password, current_user.hashed_password):
            raise AuthenticationException(message="Current password is incorrect.")

        current_user.hashed_password = hash_password(payload.new_password)
        await self.refresh_token_repository.revoke_all_for_user(current_user.id)
