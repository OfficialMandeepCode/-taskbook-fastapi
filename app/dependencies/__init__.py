"""
Module: app.dependencies

Purpose:
    Package containing every reusable FastAPI dependency: the
    request-scoped database session, repository/service factories, the
    current-authenticated-user resolver, and pagination query parameters.

Responsibilities:
    - Wire together the database, repository, and service layers via
      ``Depends()`` so routers only ever declare what they need.
    - Provide the single, reusable ``get_current_user`` dependency that
      every protected router depends on for authorization.

Usage:
    from fastapi import Depends
    from app.dependencies.auth import get_current_user
    from app.dependencies.providers import get_task_service

    @router.get("/tasks")
    async def list_tasks(
        current_user: User = Depends(get_current_user),
        service: TaskService = Depends(get_task_service),
    ):
        ...

Example:
    >>> from app.dependencies.auth import get_current_user
    >>> callable(get_current_user)
    True

Dependencies:
    - fastapi (Depends, Query, security schemes).
    - app.database, app.repositories, app.services.

Notes:
    - Dependencies here must not contain business logic; they only wire
      collaborators together. Business rules live in ``app.services``.

Author:
    TODO: Assign author name <author@example.com>
"""
