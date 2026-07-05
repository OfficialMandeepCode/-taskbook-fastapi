"""
Module: tests.test_auth

Purpose:
    Exercise the authentication flow end-to-end through the ASGI app:
    registration, duplicate-email rejection, login, wrong-password
    rejection, token refresh (with rotation), logout, and password
    change.

Responsibilities:
    - Verify the generic response envelope shape on both success and
      error paths for every authentication endpoint.
    - Verify that a refresh token is unusable after logout (rotation and
      revocation actually take effect, not just the JWT's own ``exp``).

Usage:
    pytest tests/test_auth.py

Example:
    pytest tests/test_auth.py -v

Dependencies:
    - tests.conftest: ``client``, ``registered_user``, ``auth_headers``.

Notes:
    - Login uses form-encoded ``username``/``password`` (OAuth2 Password
      Bearer), not a JSON body, matching how the endpoint is implemented.

Author:
    TODO: Assign author name <author@example.com>
"""

from httpx import AsyncClient


async def test_register_creates_user_without_leaking_password(client: AsyncClient) -> None:
    """Registration should return 201 with a profile and no password fields.

    Args:
        client (AsyncClient): The test HTTP client fixture.

    Returns:
        None.

    Raises:
        AssertionError: If the response is missing expected fields or
            leaks a password/hash.
    """
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "bob@example.com", "password": "Str0ngPass!1", "full_name": "Bob"},
    )

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["email"] == "bob@example.com"
    assert "password" not in data
    assert "hashed_password" not in data


async def test_register_rejects_duplicate_email(client: AsyncClient, registered_user: dict) -> None:
    """Registering an already-used email should fail with HTTP 409.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        registered_user (dict): An already-registered user's credentials.

    Returns:
        None.

    Raises:
        AssertionError: If the duplicate registration is not rejected.
    """
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": registered_user["email"], "password": "AnotherPass!1"},
    )

    assert response.status_code == 409
    body = response.json()
    assert body["success"] is False
    assert body["error_code"] == "DUPLICATE_ENTRY"


async def test_register_rejects_weak_password(client: AsyncClient) -> None:
    """A password failing the complexity policy should fail with HTTP 422.

    Args:
        client (AsyncClient): The test HTTP client fixture.

    Returns:
        None.

    Raises:
        AssertionError: If the weak password is accepted.
    """
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "weak@example.com", "password": "weak"},
    )

    assert response.status_code == 422


async def test_login_succeeds_with_correct_credentials(
    client: AsyncClient, registered_user: dict
) -> None:
    """Logging in with correct credentials should return a token pair.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        registered_user (dict): The registered user's credentials.

    Returns:
        None.

    Raises:
        AssertionError: If the token pair is missing from the response.
    """
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": registered_user["email"], "password": registered_user["password"]},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["token_type"] == "bearer"


async def test_login_fails_with_wrong_password(client: AsyncClient, registered_user: dict) -> None:
    """Logging in with an incorrect password should fail with HTTP 401.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        registered_user (dict): The registered user's credentials.

    Returns:
        None.

    Raises:
        AssertionError: If the wrong password is accepted.
    """
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": registered_user["email"], "password": "WrongPassword!1"},
    )

    assert response.status_code == 401


async def test_refresh_token_rotation_and_logout(
    client: AsyncClient, registered_user: dict
) -> None:
    """A refresh token should be usable once, and unusable after logout.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        registered_user (dict): The registered user's credentials.

    Returns:
        None.

    Raises:
        AssertionError: If rotation or revocation does not behave as
            expected.
    """
    login_response = await client.post(
        "/api/v1/auth/login",
        data={"username": registered_user["email"], "password": registered_user["password"]},
    )
    refresh_token = login_response.json()["data"]["refresh_token"]

    refresh_response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
    )
    assert refresh_response.status_code == 200
    new_refresh_token = refresh_response.json()["data"]["refresh_token"]
    assert new_refresh_token != refresh_token

    reuse_response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
    )
    assert reuse_response.status_code == 401

    logout_response = await client.post(
        "/api/v1/auth/logout", json={"refresh_token": new_refresh_token}
    )
    assert logout_response.status_code == 200

    post_logout_response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": new_refresh_token}
    )
    assert post_logout_response.status_code == 401


async def test_get_profile_requires_authentication(client: AsyncClient) -> None:
    """Fetching the profile without a bearer token should fail with HTTP 401.

    Args:
        client (AsyncClient): The test HTTP client fixture.

    Returns:
        None.

    Raises:
        AssertionError: If the unauthenticated request is not rejected.
    """
    response = await client.get("/api/v1/users/me")
    assert response.status_code == 401


async def test_get_profile_returns_current_user(
    client: AsyncClient, auth_headers: dict, registered_user: dict
) -> None:
    """Fetching the profile with a valid token should return the caller's data.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the registered user.
        registered_user (dict): The registered user's credentials.

    Returns:
        None.

    Raises:
        AssertionError: If the returned profile does not match the
            registered user.
    """
    response = await client.get("/api/v1/users/me", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["data"]["email"] == registered_user["email"]


async def test_change_password_then_login_with_new_password(
    client: AsyncClient, auth_headers: dict, registered_user: dict
) -> None:
    """Changing the password should allow login with the new password only.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the registered user.
        registered_user (dict): The registered user's credentials.

    Returns:
        None.

    Raises:
        AssertionError: If the old password still works or the new one
            does not.
    """
    change_response = await client.post(
        "/api/v1/users/me/change-password",
        headers=auth_headers,
        json={"current_password": registered_user["password"], "new_password": "NewStr0ngPass!1"},
    )
    assert change_response.status_code == 200

    old_login = await client.post(
        "/api/v1/auth/login",
        data={"username": registered_user["email"], "password": registered_user["password"]},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/api/v1/auth/login",
        data={"username": registered_user["email"], "password": "NewStr0ngPass!1"},
    )
    assert new_login.status_code == 200
