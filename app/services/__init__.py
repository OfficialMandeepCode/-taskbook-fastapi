"""
Module: app.services

Purpose:
    Package containing the application's business logic layer: one
    service per bounded area (authentication, users, tasks, categories),
    each orchestrating one or more repositories.

Responsibilities:
    - Enforce business rules (uniqueness, ownership, state transitions)
      that span more than a single query.
    - Translate repository results (or their absence) into the
      application's typed exceptions (``app.exceptions.base``).
    - Be the ONLY layer routers call into; routers never talk to
      repositories directly.

Usage:
    from app.services.task_service import TaskService

    service = TaskService(task_repository, category_repository)
    task = await service.create_task(user_id, payload)

Example:
    >>> from app.services.task_service import TaskService
    >>> isinstance(TaskService, type)
    True

Dependencies:
    - app.repositories: the data-access layer each service composes.
    - app.exceptions.base: the exceptions services raise on rule violations.

Notes:
    - Services never import FastAPI (``Request``, ``HTTPException``,
      etc.); they are framework-agnostic so they can be unit-tested
      without spinning up the ASGI app.

Author:
    TODO: Assign author name <author@example.com>
"""
