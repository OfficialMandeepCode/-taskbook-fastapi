"""
Module: app.schemas.task

Purpose:
    Define the request/response contracts for task CRUD, filtering,
    search, sorting, and pagination.

Responsibilities:
    - Validate task creation/update payloads, including the fixed
      ``TaskStatus``/``TaskPriority`` enums.
    - Expose a response schema built directly from the ORM model.

Usage:
    from app.schemas.task import TaskCreate, TaskUpdate, TaskResponse

Example:
    >>> from app.schemas.task import TaskCreate
    >>> TaskCreate(title="Write report", category_id=some_uuid)

Dependencies:
    - pydantic v2.
    - app.models.enums: TaskStatus, TaskPriority.
    - app.validators.common_validators: non-blank string rule.

Notes:
    - ``TaskUpdate`` makes every field optional to support partial
      (PATCH-style) updates; the service layer only applies fields that
      were explicitly provided (via ``model_dump(exclude_unset=True)``).

Author:
    TODO: Assign author name <author@example.com>
"""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.models.enums import TaskPriority, TaskStatus
from app.validators.common_validators import validate_non_blank_string

NonBlankStr = Annotated[str, AfterValidator(validate_non_blank_string)]


class TaskCreate(BaseModel):
    """Request payload for creating a task.

    Usage example:
        >>> TaskCreate(title="Write report", category_id=category_id, priority=TaskPriority.HIGH)
    """

    title: NonBlankStr = Field(..., max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    category_id: UUID = Field(..., description="The category this task belongs to.")
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    priority: TaskPriority = Field(default=TaskPriority.MEDIUM)
    due_date: datetime | None = Field(default=None)


class TaskUpdate(BaseModel):
    """Request payload for partially updating a task. All fields optional.

    Usage example:
        >>> TaskUpdate(status=TaskStatus.COMPLETED)
    """

    title: NonBlankStr | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    category_id: UUID | None = Field(default=None)
    status: TaskStatus | None = Field(default=None)
    priority: TaskPriority | None = Field(default=None)
    due_date: datetime | None = Field(default=None)


class TaskResponse(BaseModel):
    """Public-facing representation of a task.

    Usage example:
        >>> TaskResponse.model_validate(task_orm_instance)
    """

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: datetime | None
    category_id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime
