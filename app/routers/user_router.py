"""
Module: app.routers.user_router

Purpose:
    Expose endpoints for the authenticated user's own profile: fetching
    it and changing the account password.

Responsibilities:
    - Require authentication via ``get_current_user`` on every route.
    - Delegate all business logic to ``UserService``.
    - Wrap every response in the generic ``ApiResponse`` envelope.

Usage:
    from app.routers.user_router import router as user_router
    app.include_router(user_router, prefix=settings.api_v1_prefix)

Example:
    GET  {api_v1_prefix}/users/me
    POST {api_v1_prefix}/users/me/change-password  {"current_password": "...", "new_password": "..."}

Dependencies:
    - app.dependencies.auth.get_current_user.
    - app.dependencies.providers.get_user_service.
    - app.services.user_service.UserService.

Notes:
    - There is no "get any user by id" endpoint; per the specification,
      users may only ever access their own data, so the only readable
      user is the caller themself, resolved from the bearer token.

Author:
    TODO: Assign author name <author@example.com>
"""

from fastapi import APIRouter, Depends

from app.core.constants import ApiTag, Message
from app.dependencies.auth import get_current_user
from app.dependencies.providers import get_user_service
from app.models.user import User
from app.schemas.response import ApiResponse, success_response
from app.schemas.user import ChangePasswordRequest, UserResponse
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=[ApiTag.USERS])


@router.get(
    "/me",
    response_model=ApiResponse[UserResponse],
    summary="Get the current user's profile",
)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> ApiResponse[UserResponse]:
    """Return the authenticated user's own profile.

    Args:
        current_user (User): The authenticated user, resolved from the
            bearer token.
        service (UserService): Injected user service.

    Returns:
        ApiResponse[UserResponse]: The caller's public profile, wrapped
        in the standard envelope.

    Raises:
        None.

    Example:
        >>> await get_my_profile(current_user, service)
    """
    profile = service.get_profile(current_user)
    return success_response(
        data=UserResponse.model_validate(profile), message=Message.PROFILE_FETCHED
    )


@router.post(
    "/me/change-password",
    response_model=ApiResponse[None],
    summary="Change the current user's password",
    description="Revokes every existing refresh token; the caller must log in again on other devices.",
    responses={401: {"description": "The supplied current password is incorrect."}},
)
async def change_my_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> ApiResponse[None]:
    """Change the authenticated user's password.

    Args:
        payload (ChangePasswordRequest): The current and new passwords.
        current_user (User): The authenticated user, resolved from the
            bearer token.
        service (UserService): Injected user service.

    Returns:
        ApiResponse[None]: A confirmation message with no payload.

    Raises:
        AuthenticationException: Translated to HTTP 401 if
            ``current_password`` does not match.

    Example:
        >>> await change_my_password(payload, current_user, service)
    """
    await service.change_password(current_user, payload)
    return success_response(data=None, message=Message.PASSWORD_CHANGED)
