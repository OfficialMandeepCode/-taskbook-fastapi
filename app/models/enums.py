"""
Module: app.models.enums

Purpose:
    Define the fixed, closed sets of values for task status and task
    priority, shared by the ORM layer (column type), the Pydantic
    schemas (request/response validation), and the service layer
    (business rules).

Responsibilities:
    - Provide ``TaskStatus`` with the four lifecycle states a task can be
      in: pending, in progress, completed, archived.
    - Provide ``TaskPriority`` with the four priority levels: low,
      medium, high, critical.

Usage:
    from app.models.enums import TaskStatus, TaskPriority

    task.status = TaskStatus.IN_PROGRESS
    task.priority = TaskPriority.HIGH

Example:
    >>> from app.models.enums import TaskStatus
    >>> TaskStatus.PENDING.value
    'pending'

Dependencies:
    - Standard library ``enum``.

Notes:
    - These are stored as native/CHECK-constrained enum columns (see
      ``app.models.task``). Adding a new status or priority value
      requires both a code change here and an Alembic migration.

Author:
    TODO: Assign author name <author@example.com>
"""

from enum import StrEnum


class TaskStatus(StrEnum):
    """The lifecycle states a task can move through."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class TaskPriority(StrEnum):
    """The urgency levels that can be assigned to a task."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
