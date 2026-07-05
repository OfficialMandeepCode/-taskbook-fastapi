"""
Module: app.validators.common_validators

Purpose:
    Provide the concrete validation functions referenced by
    ``app.schemas`` for password strength and non-blank text fields.

Responsibilities:
    - Enforce a minimum password complexity policy (length, upper/lower
      case, digit) at the schema layer, before any service/repository
      code runs.
    - Enforce that free-text identifying fields (task titles, category
      names) are not empty or whitespace-only, and normalize them by
      stripping surrounding whitespace.

Usage:
    from typing import Annotated
    from pydantic import AfterValidator
    from app.validators.common_validators import validate_password_strength

    StrongPassword = Annotated[str, AfterValidator(validate_password_strength)]

Example:
    >>> validate_password_strength("Str0ngPass!")
    'Str0ngPass!'

Dependencies:
    - Standard library ``re``.

Notes:
    - Keep messages user-facing and specific (which rule failed) so the
      client can present actionable feedback, without echoing back the
      submitted password.

Author:
    TODO: Assign author name <author@example.com>
"""

import re

_MIN_PASSWORD_LENGTH = 8
_HAS_UPPERCASE = re.compile(r"[A-Z]")
_HAS_LOWERCASE = re.compile(r"[a-z]")
_HAS_DIGIT = re.compile(r"\d")


def validate_password_strength(value: str) -> str:
    """Validate that a password meets the minimum complexity policy.

    Args:
        value (str): The candidate plaintext password.

    Returns:
        str: The same password, unchanged, if it passes validation.

    Raises:
        ValueError: If the password is shorter than 8 characters, or is
            missing an uppercase letter, a lowercase letter, or a digit.

    Example:
        >>> validate_password_strength("Str0ngPass!")
        'Str0ngPass!'
        >>> validate_password_strength("weak")
        Traceback (most recent call last):
            ...
        ValueError: Password must be at least 8 characters long.
    """
    if len(value) < _MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {_MIN_PASSWORD_LENGTH} characters long.")
    if not _HAS_UPPERCASE.search(value):
        raise ValueError("Password must contain at least one uppercase letter.")
    if not _HAS_LOWERCASE.search(value):
        raise ValueError("Password must contain at least one lowercase letter.")
    if not _HAS_DIGIT.search(value):
        raise ValueError("Password must contain at least one digit.")
    return value


def validate_non_blank_string(value: str) -> str:
    """Validate and normalize a required free-text field.

    Args:
        value (str): The candidate string (e.g. a task title or category
            name).

    Returns:
        str: The value with surrounding whitespace stripped.

    Raises:
        ValueError: If the value is empty or contains only whitespace.

    Example:
        >>> validate_non_blank_string("  Work  ")
        'Work'
        >>> validate_non_blank_string("   ")
        Traceback (most recent call last):
            ...
        ValueError: This field must not be empty or blank.
    """
    stripped = value.strip()
    if not stripped:
        raise ValueError("This field must not be empty or blank.")
    return stripped
