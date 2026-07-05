"""
Module: app.schemas.user

Purpose:
    Define the request/response contracts for user registration, profile
    retrieval, and password change.

Responsibilities:
    - Validate registration input, including password complexity.
    - Expose a response schema that deliberately excludes
      ``hashed_password`` and any other internal-only field.

Usage:
    from app.schemas.user import UserCreate, UserResponse, ChangePasswordRequest

Example:
    >>> from app.schemas.user import UserCreate
    >>> UserCreate(email="alice@example.com", password="Str0ngPass!")

Dependencies:
    - pydantic v2 (EmailStr requires the "email-validator" package).
    - app.validators.common_validators: password strength rule.

Notes:
    - ``UserResponse`` uses ``from_attributes=True`` so it can be built
      directly from an ``app.models.user.User`` ORM instance without a
      manual field-by-field mapping.

Author:
    TODO: Assign author name <author@example.com>
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field

from app.validators.common_validators import validate_password_strength

StrongPassword = Annotated[str, AfterValidator(validate_password_strength)]


class UserCreate(BaseModel):
    """Request payload for user registration.

    Usage example:
        >>> UserCreate(email="alice@example.com", password="Str0ngPass!", full_name="Alice")
    """

    email: EmailStr = Field(..., description="A unique, valid email address.")
    password: StrongPassword = Field(
        ...,
        min_length=8,
        max_length=128,
        description="At least 8 characters, with an uppercase letter, a lowercase letter, and a digit.",
    )
    full_name: str | None = Field(
        default=None, max_length=150, description="Optional display name."
    )


class UserResponse(BaseModel):
    """Public-facing representation of a user; excludes the password hash.

    Usage example:
        >>> UserResponse.model_validate(user_orm_instance)
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ChangePasswordRequest(BaseModel):
    """Request payload for changing the current user's password.

    Usage example:
        >>> ChangePasswordRequest(current_password="Old1234!", new_password="New1234!")
    """

    current_password: str = Field(..., description="The user's existing password.")
    new_password: StrongPassword = Field(
        ...,
        min_length=8,
        max_length=128,
        description="The new password; must meet the same complexity policy as registration.",
    )
