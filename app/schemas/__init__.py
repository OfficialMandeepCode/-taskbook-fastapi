"""
Module: app.schemas

Purpose:
    Package containing every Pydantic v2 model used at the API boundary:
    request bodies, response bodies, and the generic success/error
    response envelopes.

Responsibilities:
    - Validate and document every request/response shape exposed by the
      routers.
    - Keep ORM models (``app.models``) and API contracts (``app.schemas``)
      decoupled, so internal schema changes do not automatically change
      the public API.

Usage:
    from app.schemas.response import ApiResponse
    from app.schemas.task import TaskCreate, TaskResponse

Example:
    >>> from app.schemas.response import ApiResponse
    >>> ApiResponse[str](message="ok", data="hello").success
    True

Dependencies:
    - pydantic v2.

Notes:
    - Schemas must never expose ORM-only or security-sensitive fields
      (e.g. ``hashed_password``); each response schema explicitly lists
      only the fields safe to return to a client.

Author:
    TODO: Assign author name <author@example.com>
"""
