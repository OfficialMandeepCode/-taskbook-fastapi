"""
Module: app.schemas.auth

Purpose:
    Define the request/response contracts for the token issuance,
    refresh, and logout endpoints.

Responsibilities:
    - Represent the JWT token pair returned on login and refresh.
    - Represent the refresh-token payload used by both the refresh and
      logout endpoints.

Usage:
    from app.schemas.auth import TokenResponse, RefreshTokenRequest

Example:
    >>> from app.schemas.auth import TokenResponse
    >>> TokenResponse(access_token="...", refresh_token="...", expires_in=1800)

Dependencies:
    - pydantic v2.

Notes:
    - The login endpoint itself deliberately does NOT use a custom
      Pydantic body; it uses FastAPI's ``OAuth2PasswordRequestForm``
      (form-encoded ``username``/``password``) so the interactive
      ``/docs`` "Authorize" button works out of the box, per the OAuth2
      Password Bearer flow required by the specification.

Author:
    TODO: Assign author name <author@example.com>
"""

from pydantic import BaseModel, Field


class TokenResponse(BaseModel):
    """The JWT access/refresh token pair issued on login or refresh.

    Usage example:
        >>> TokenResponse(access_token="eyJ...", refresh_token="eyJ...", expires_in=1800)
    """

    access_token: str = Field(..., description="Short-lived JWT used to authenticate API requests.")
    refresh_token: str = Field(..., description="Long-lived JWT used to obtain a new access token.")
    token_type: str = Field(default="bearer", description="Always 'bearer' for this API.")
    expires_in: int = Field(..., description="Seconds until the access token expires.")


class RefreshTokenRequest(BaseModel):
    """Request payload for exchanging a refresh token for a new access token.

    Usage example:
        >>> RefreshTokenRequest(refresh_token="eyJ...")
    """

    refresh_token: str = Field(..., description="A previously issued, still-valid refresh token.")


class LogoutRequest(BaseModel):
    """Request payload for revoking a refresh token (logging out one session).

    Usage example:
        >>> LogoutRequest(refresh_token="eyJ...")
    """

    refresh_token: str = Field(..., description="The refresh token to revoke.")
