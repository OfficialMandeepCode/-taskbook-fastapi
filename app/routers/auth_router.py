"""
Module: app.routers.auth_router

Purpose:
    Expose the authentication endpoints: registration, login (OAuth2
    Password Bearer), access-token refresh, and logout.

Responsibilities:
    - Validate request payloads via Pydantic schemas.
    - Delegate all business logic to ``AuthService``.
    - Wrap every response in the generic ``ApiResponse`` envelope.

Usage:
    from app.routers.auth_router import router as auth_router
    app.include_router(auth_router, prefix=settings.api_v1_prefix)

Example:
    POST {api_v1_prefix}/auth/register  {"email": "...", "password": "..."}
    POST {api_v1_prefix}/auth/login     (form: username, password)
    POST {api_v1_prefix}/auth/refresh   {"refresh_token": "..."}
    POST {api_v1_prefix}/auth/logout    {"refresh_token": "..."}

Dependencies:
    - app.dependencies.providers.get_auth_service.
    - app.services.auth_service.AuthService.
    - app.schemas.auth, app.schemas.user, app.schemas.response.

Notes:
    - ``/login`` intentionally uses ``OAuth2PasswordRequestForm`` (form
      data with a ``username``/``password`` pair) rather than a JSON
      body, so the interactive Swagger UI "Authorize" button works
      out of the box; ``username`` is treated as the account's email.

Author:
    TODO: Assign author name <author@example.com>
"""

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.constants import ApiTag, Message
from app.dependencies.providers import get_auth_service
from app.schemas.auth import LogoutRequest, RefreshTokenRequest, TokenResponse
from app.schemas.response import ApiResponse, success_response
from app.schemas.user import UserCreate, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=[ApiTag.AUTH])


@router.post(
    "/register",
    response_model=ApiResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Create a new user account with a unique email and a password meeting the complexity policy.",
    responses={409: {"description": "A user with this email already exists."}},
)
async def register(
    payload: UserCreate,
    service: AuthService = Depends(get_auth_service),
) -> ApiResponse[UserResponse]:
    """Register a new user account.

    Args:
        payload (UserCreate): The registration request body.
        service (AuthService): Injected authentication service.

    Returns:
        ApiResponse[UserResponse]: The newly created user's public
        profile, wrapped in the standard envelope.

    Raises:
        DuplicateEntryException: Translated to HTTP 409 if the email is
            already registered.

    Example:
        >>> await register(UserCreate(email="a@b.com", password="Str0ngPass!"), service)
    """
    user = await service.register(payload)
    return success_response(data=UserResponse.model_validate(user), message=Message.USER_REGISTERED)


@router.post(
    "/login",
    response_model=ApiResponse[TokenResponse],
    summary="Authenticate and obtain an access/refresh token pair",
    description=(
        "OAuth2 Password Bearer flow. Submit the account email as 'username' "
        "and the password as 'password', both as form fields."
    ),
    responses={401: {"description": "Invalid email or password."}},
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    service: AuthService = Depends(get_auth_service),
) -> ApiResponse[TokenResponse]:
    """Authenticate a user and issue a JWT access/refresh token pair.

    Args:
        form_data (OAuth2PasswordRequestForm): The OAuth2 form payload;
            ``form_data.username`` is the account email.
        service (AuthService): Injected authentication service.

    Returns:
        ApiResponse[TokenResponse]: The issued access token, refresh
        token, and access token expiry, wrapped in the standard
        envelope.

    Raises:
        AuthenticationException: Translated to HTTP 401 if the
            credentials are invalid or the account is deactivated.

    Example:
        >>> await login(form_data, service)
    """
    user = await service.authenticate(form_data.username, form_data.password)
    tokens = await service.issue_tokens(user)
    return success_response(data=tokens, message=Message.LOGIN_SUCCESS)


@router.post(
    "/refresh",
    response_model=ApiResponse[TokenResponse],
    summary="Exchange a refresh token for a new token pair",
    description="Rotates the refresh token: the presented token is revoked and a new pair is issued.",
    responses={401: {"description": "Refresh token is invalid, revoked, or expired."}},
)
async def refresh(
    payload: RefreshTokenRequest,
    service: AuthService = Depends(get_auth_service),
) -> ApiResponse[TokenResponse]:
    """Exchange a valid refresh token for a new access/refresh token pair.

    Args:
        payload (RefreshTokenRequest): The refresh token to exchange.
        service (AuthService): Injected authentication service.

    Returns:
        ApiResponse[TokenResponse]: The newly issued token pair, wrapped
        in the standard envelope.

    Raises:
        AuthenticationException: Translated to HTTP 401 if the token is
            invalid, expired, revoked, or belongs to a deactivated
            account.

    Example:
        >>> await refresh(RefreshTokenRequest(refresh_token="eyJ..."), service)
    """
    tokens = await service.refresh_access_token(payload.refresh_token)
    return success_response(data=tokens, message=Message.TOKEN_REFRESHED)


@router.post(
    "/logout",
    response_model=ApiResponse[None],
    summary="Revoke a refresh token",
    description="Ends the session associated with the given refresh token.",
)
async def logout(
    payload: LogoutRequest,
    service: AuthService = Depends(get_auth_service),
) -> ApiResponse[None]:
    """Revoke a refresh token, logging out the session it belongs to.

    Args:
        payload (LogoutRequest): The refresh token to revoke.
        service (AuthService): Injected authentication service.

    Returns:
        ApiResponse[None]: A confirmation message with no payload.

    Raises:
        AuthenticationException: Translated to HTTP 401 if the token is
            malformed, expired, or not a refresh token.

    Example:
        >>> await logout(LogoutRequest(refresh_token="eyJ..."), service)
    """
    await service.logout(payload.refresh_token)
    return success_response(data=None, message=Message.LOGOUT_SUCCESS)
