"""
Module: app.routers

Purpose:
    Package containing every FastAPI ``APIRouter``: authentication,
    users, tasks, and categories. Each router is a thin HTTP adapter over
    the corresponding service.

Responsibilities:
    - Declare routes, request/response models, status codes, and OpenAPI
      metadata (tags, summaries, descriptions, documented error
      responses).
    - Delegate all business logic to ``app.services``; a router function
      body should read as: validate/resolve dependencies, call one
      service method, wrap the result in the response envelope.

Usage:
    from app.routers.task_router import router as task_router
    app.include_router(task_router, prefix=settings.api_v1_prefix)

Example:
    >>> from app.routers.task_router import router
    >>> router.prefix
    '/tasks'

Dependencies:
    - fastapi.APIRouter.
    - app.dependencies: authentication and service/repository providers.
    - app.services: the business logic each router delegates to.

Notes:
    - No router imports another router; cross-cutting concerns (auth,
      pagination) are shared via ``app.dependencies``, not by importing
      between router modules.

Author:
    TODO: Assign author name <author@example.com>
"""
