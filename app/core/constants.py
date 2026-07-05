"""
Module: app.core.constants

Purpose:
    Centralize literal values (OpenAPI tag names, auth scheme names,
    reusable response messages) that would otherwise be duplicated as
    "magic strings" across routers and services.

Responsibilities:
    - Provide named constants for OpenAPI tags so router registration and
      documentation stay in sync.
    - Provide standard success-message strings for the generic response
      envelope, keeping wording consistent across endpoints.

Usage:
    from app.core.constants import ApiTag, Message

    router = APIRouter(prefix="/tasks", tags=[ApiTag.TASKS])
    return success_response(data=task, message=Message.TASK_CREATED)

Example:
    >>> from app.core.constants import ApiTag
    >>> ApiTag.TASKS
    'Tasks'

Dependencies:
    - None (pure constants module).

Notes:
    - Do not put environment-configurable values here; those belong in
      ``app.core.config``. This module is only for values that are fixed
      at code-level regardless of environment.

Author:
    TODO: Assign author name <author@example.com>
"""

from enum import StrEnum


class ApiTag(StrEnum):
    """OpenAPI tags used to group endpoints in the generated documentation."""

    AUTH = "Authentication"
    USERS = "Users"
    TASKS = "Tasks"
    CATEGORIES = "Categories"
    HEALTH = "Health"


class Message:
    """Reusable, user-facing success messages for the response envelope."""

    USER_REGISTERED = "User registered successfully."
    LOGIN_SUCCESS = "Login successful."
    LOGOUT_SUCCESS = "Logout successful."
    TOKEN_REFRESHED = "Access token refreshed successfully."
    PASSWORD_CHANGED = "Password changed successfully."
    PROFILE_FETCHED = "Profile fetched successfully."

    TASK_CREATED = "Task created successfully."
    TASK_FETCHED = "Task fetched successfully."
    TASKS_FETCHED = "Tasks fetched successfully."
    TASK_UPDATED = "Task updated successfully."
    TASK_DELETED = "Task deleted successfully."

    CATEGORY_CREATED = "Category created successfully."
    CATEGORY_FETCHED = "Category fetched successfully."
    CATEGORIES_FETCHED = "Categories fetched successfully."
    CATEGORY_UPDATED = "Category updated successfully."
    CATEGORY_DELETED = "Category deleted successfully."


AUTHORIZATION_HEADER = "Authorization"
BEARER_TOKEN_PREFIX = "Bearer"
