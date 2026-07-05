"""
Module: app.schemas.category

Purpose:
    Define the request/response contracts for category CRUD endpoints.

Responsibilities:
    - Validate category names (non-blank, length-bounded).
    - Expose a response schema built directly from the ORM model.

Usage:
    from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryResponse

Example:
    >>> from app.schemas.category import CategoryCreate
    >>> CategoryCreate(name="Work")

Dependencies:
    - pydantic v2.
    - app.validators.common_validators: non-blank string rule.

Notes:
    - Per-owner uniqueness of the category name is enforced at the
      database level (see ``app.models.category.Category``) and
      surfaced as a ``DuplicateEntryException`` by the service layer,
      not re-validated here (schema validation cannot see other rows).

Author:
    TODO: Assign author name <author@example.com>
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.validators.common_validators import validate_non_blank_string

NonBlankStr = Annotated[str, AfterValidator(validate_non_blank_string)]


class CategoryCreate(BaseModel):
    """Request payload for creating a category.

    Usage example:
        >>> CategoryCreate(name="Work")
    """

    name: NonBlankStr = Field(..., max_length=100, description="The category's display name.")


class CategoryUpdate(BaseModel):
    """Request payload for partially updating a category.

    Usage example:
        >>> CategoryUpdate(name="Personal")
    """

    name: NonBlankStr | None = Field(default=None, max_length=100)


class CategoryResponse(BaseModel):
    """Public-facing representation of a category.

    Usage example:
        >>> CategoryResponse.model_validate(category_orm_instance)
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    user_id: UUID
    created_at: datetime
    updated_at: datetime
