"""
Module: app.dependencies.auth

Purpose:
    Provide the OAuth2 Password Bearer scheme and the single
    ``get_current_user`` dependency that every protected router uses for
    authentication and, by extension, ownership-based authorization.

Responsibilities:
    - Declare the OAuth2 password bearer scheme pointing at the login
      endpoint, which is what makes the interactive ``/docs`` "Authorize"
      button work.
    - Decode and validate the bearer access token, resolve it to a
      ``User`` row, and reject inactive/unknown users.

Usage:
    from fastapi import Depends
    from app.dependencies.auth import get_current_user
    from app.models.user import User

    @router.get("/protected")
    async def protected(current_user: User = Depends(get_current_user)):
        ...

Example:
    >>> from app.dependencies.auth import get_current_user
    >>> callable(get_current_user)
    True

Dependencies:
    - fastapi.security.OAuth2PasswordBearer.
    - app.core.security: decode_token, TokenType.
    - app.dependencies.providers.get_user_repository.
    - app.exceptions.base.AuthenticationException.

Notes:
    - This is the ONLY dependency that should ever decode a JWT; every
      other layer receives an already-resolved ``User`` instance,
      keeping token handling in one auditable place.

Author:
    TODO: Assign author name <author@example.com>
"""

from uuid import UUID

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from app.core.config import get_settings
from app.core.security import TokenType, decode_token
from app.dependencies.providers import get_user_repository
from app.exceptions.base import AuthenticationException
from app.models.user import User
from app.repositories.user_repository import UserRepository

_settings = get_settings()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{_settings.api_v1_prefix}/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    user_repository: UserRepository = Depends(get_user_repository),
) -> User:
    """Resolve the bearer access token in the request to an active ``User``.

    Args:
        token (str): The bearer token extracted from the ``Authorization``
            header by ``oauth2_scheme``.
        user_repository (UserRepository): Injected repository used to
            look up the user referenced by the token's ``sub`` claim.

    Returns:
        User: The authenticated, active user making the request.

    Raises:
        AuthenticationException: If the token is invalid/expired/not an
            access token, its ``sub`` claim is not a valid user id, or
            the referenced user does not exist or is deactivated.

    Example:
        >>> current_user = await get_current_user(token, user_repository)
    """
    payload = decode_token(token, expected_type=TokenType.ACCESS)

    try:
        user_id = UUID(payload["sub"])
    except (KeyError, ValueError, TypeError) as exc:
        raise AuthenticationException(message="Invalid authentication token.") from exc

    user = await user_repository.get_by_id(user_id)
    if user is None or not user.is_active:
        raise AuthenticationException(message="User not found or inactive.")

    return user
