"""
Module: app.core.security

Purpose:
    Provide the low-level security primitives the rest of the application
    builds on: password hashing/verification and JSON Web Token (JWT)
    creation/decoding for access and refresh tokens.

Responsibilities:
    - Hash and verify user passwords using bcrypt via pwdlib, never
      storing or returning plaintext passwords.
    - Create signed JWT access tokens (short-lived) and refresh tokens
      (long-lived, carrying a unique ``jti`` so they can be individually
      revoked/rotated by the persistence layer).
    - Decode and validate JWTs, distinguishing access tokens from refresh
      tokens via a ``type`` claim, and translating any failure into a
      single well-known exception type the rest of the app can catch.

Usage:
    from app.core.security import hash_password, verify_password
    from app.core.security import create_access_token, decode_token

    hashed = hash_password("Str0ngP@ss!")
    assert verify_password("Str0ngP@ss!", hashed)

    token = create_access_token(subject="42")
    payload = decode_token(token, expected_type="access")

Example:
    >>> from app.core.security import hash_password, verify_password
    >>> hashed = hash_password("correct-horse-battery-staple")
    >>> verify_password("correct-horse-battery-staple", hashed)
    True

Dependencies:
    - pwdlib[bcrypt]: password hashing.
    - pyjwt: JWT encode/decode.
    - app.core.config: JWT secret, algorithm, and expiry settings.
    - app.exceptions.base: raises AuthenticationException on invalid tokens.

Notes:
    - The JWT secret (``JWT_SECRET_KEY``) must never be hardcoded; it is
      always sourced from environment configuration via ``get_settings``.
    - Refresh tokens are opaque to this module beyond their claims; token
      *revocation* (e.g. on logout) is enforced by the repository layer
      checking the ``jti`` against the ``refresh_tokens`` table, not by
      this module.

Author:
    TODO: Assign author name <author@example.com>
"""

import uuid
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any

import jwt
from pwdlib import PasswordHash
from pwdlib.hashers.bcrypt import BcryptHasher

from app.core.config import get_settings
from app.exceptions.base import AuthenticationException


class TokenType(StrEnum):
    """Enumerates the two categories of JWT issued by this application.

    Purpose:
        Prevent a refresh token from being accepted where an access
        token is required (and vice versa) by embedding an explicit
        ``type`` claim that callers must check.

    Usage example:
        >>> TokenType.ACCESS.value
        'access'
    """

    ACCESS = "access"
    REFRESH = "refresh"


def _get_password_context() -> PasswordHash:
    """Build the pwdlib ``PasswordHash`` engine used for password hashing.

    Args:
        None.

    Returns:
        PasswordHash: A bcrypt-backed hasher engine configured with the
        work-factor (rounds) from application settings.

    Raises:
        None.

    Example:
        >>> ctx = _get_password_context()
        >>> isinstance(ctx, PasswordHash)
        True
    """
    settings = get_settings()
    return PasswordHash(hashers=[BcryptHasher(rounds=settings.password_bcrypt_rounds)])


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password for storage.

    Args:
        plain_password (str): The user-supplied plaintext password.

    Returns:
        str: A salted bcrypt hash safe to persist in the database. The
        plaintext password is never stored or logged.

    Raises:
        None.

    Example:
        >>> hashed = hash_password("Str0ngP@ss!")
        >>> hashed.startswith("$2b$")
        True
    """
    return _get_password_context().hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash.

    Args:
        plain_password (str): The password supplied at login time.
        hashed_password (str): The bcrypt hash retrieved from the
            ``users`` table for the candidate account.

    Returns:
        bool: True if the password matches the hash, False otherwise.

    Raises:
        None. Malformed or unverified hashes are treated as a non-match rather
            than raising, so callers can always respond with a generic
            "invalid credentials" error.

    Example:
        >>> hashed = hash_password("Str0ngP@ss!")
        >>> verify_password("wrong-password", hashed)
        False
    """
    try:
        return _get_password_context().verify(plain_password, hashed_password)
    except (ValueError, Exception):
        return False


def _create_token(
    subject: str,
    token_type: TokenType,
    expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> tuple[str, str, datetime]:
    """Encode a signed JWT with standard claims.

    Args:
        subject (str): The value for the ``sub`` claim (the user id).
        token_type (TokenType): Whether this is an access or refresh token.
        expires_delta (timedelta): How long the token remains valid.
        extra_claims (dict[str, Any] | None): Additional claims to embed
            (unused for access tokens; reserved for future extension).

    Returns:
        tuple[str, str, datetime]: A 3-tuple of ``(encoded_token, jti,
        expires_at)`` so callers that need to persist the token id
        (refresh tokens) do not have to re-decode it immediately after.

    Raises:
        None.

    Example:
        >>> token, jti, exp = _create_token("1", TokenType.ACCESS, timedelta(minutes=5))
        >>> isinstance(token, str)
        True
    """
    settings = get_settings()
    now = datetime.now(UTC)
    expires_at = now + expires_delta
    jti = str(uuid.uuid4())
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type.value,
        "iat": now,
        "exp": expires_at,
        "jti": jti,
    }
    if extra_claims:
        payload.update(extra_claims)
    encoded = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return encoded, jti, expires_at


def create_access_token(subject: str) -> str:
    """Create a short-lived JWT access token for an authenticated user.

    Args:
        subject (str): The authenticated user's id, embedded as ``sub``.

    Returns:
        str: The encoded JWT access token.

    Raises:
        None.

    Example:
        >>> token = create_access_token(subject="42")
        >>> len(token.split(".")) == 3
        True
    """
    settings = get_settings()
    expires_delta = timedelta(minutes=settings.jwt_access_token_expire_minutes)
    token, _jti, _exp = _create_token(subject, TokenType.ACCESS, expires_delta)
    return token


def create_refresh_token(subject: str) -> tuple[str, str, datetime]:
    """Create a long-lived JWT refresh token for an authenticated user.

    Args:
        subject (str): The authenticated user's id, embedded as ``sub``.

    Returns:
        tuple[str, str, datetime]: The encoded refresh token, its unique
        ``jti``, and its expiry timestamp. The caller (auth service) is
        responsible for persisting ``jti`` and ``expires_at`` so the
        token can later be revoked (logout) or rotated (refresh).

    Raises:
        None.

    Example:
        >>> token, jti, expires_at = create_refresh_token(subject="42")
        >>> isinstance(jti, str)
        True
    """
    settings = get_settings()
    expires_delta = timedelta(days=settings.jwt_refresh_token_expire_days)
    return _create_token(subject, TokenType.REFRESH, expires_delta)


def decode_token(token: str, expected_type: TokenType) -> dict[str, Any]:
    """Decode and validate a JWT, enforcing the expected token type.

    Args:
        token (str): The encoded JWT presented by the client.
        expected_type (TokenType): The token category the caller requires
            (``ACCESS`` for protected endpoints, ``REFRESH`` for the
            token-refresh endpoint).

    Returns:
        dict[str, Any]: The decoded JWT claims (``sub``, ``type``, ``iat``,
        ``exp``, ``jti``).

    Raises:
        AuthenticationException: If the token is expired, malformed,
            has an invalid signature, or does not match
            ``expected_type``.

    Example:
        >>> token = create_access_token(subject="42")
        >>> decode_token(token, TokenType.ACCESS)["sub"]
        '42'
    """
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationException(message="Token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationException(message="Token is invalid.") from exc

    if payload.get("type") != expected_type.value:
        raise AuthenticationException(
            message=f"Expected a {expected_type.value} token but received a "
            f"{payload.get('type', 'unknown')} token."
        )
    return payload