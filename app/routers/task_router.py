"""
Module: app.routers.task_router

Purpose:
    Expose CRUD endpoints for the authenticated user's own tasks,
    including filtering by category/status/priority, title search,
    sorting, and pagination.

Responsibilities:
    - Require authentication via ``get_current_user`` on every route.
    - Declare and validate list-endpoint query parameters (filters,
      search, sort, pagination).
    - Delegate all business logic to ``TaskService``.
    - Wrap every response in the generic ``ApiResponse`` envelope,
      attaching ``PaginationMeta`` on the list endpoint.

Usage:
    from app.routers.task_router import router as task_router
    app.include_router(task_router, prefix=settings.api_v1_prefix)

Example:
    POST   {api_v1_prefix}/tasks
    GET    {api_v1_prefix}/tasks?status=pending&priority=high&page=1&page_size=20
    GET    {api_v1_prefix}/tasks/{id}
    PATCH  {api_v1_prefix}/tasks/{id}   {"status": "completed"}
    DELETE {api_v1_prefix}/tasks/{id}

Dependencies:
    - app.dependencies.auth.get_current_user.
    - app.dependencies.pagination.get_pagination_params.
    - app.dependencies.providers.get_task_service.
    - app.services.task_service.TaskService.
    - app.utils.pagination_utils.build_pagination_meta.

Notes:
    - ``sort_by`` is restricted to a fixed ``Literal`` whitelist so an
      API consumer cannot request sorting by an arbitrary/nonexistent
      column.
    - The update endpoint uses ``PATCH`` (not ``PUT``) because
      ``TaskUpdate`` is a partial update: only the fields the client
      sends are changed.

Author:
    TODO: Assign author name <author@example.com>
"""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.core.constants import ApiTag, Message
from app.dependencies.auth import get_current_user
from app.dependencies.pagination import PaginationParams, get_pagination_params
from app.dependencies.providers import get_task_service
from app.models.enums import TaskPriority, TaskStatus
from app.models.user import User
from app.schemas.response import ApiResponse, success_response
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate
from app.services.task_service import TaskService
from app.utils.pagination_utils import build_pagination_meta

router = APIRouter(prefix="/tasks", tags=[ApiTag.TASKS])

SortByField = Literal["created_at", "updated_at", "due_date", "title", "priority", "status"]
SortOrder = Literal["asc", "desc"]


@router.post(
    "",
    response_model=ApiResponse[TaskResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a task",
    responses={404: {"description": "The given category does not exist for this user."}},
)
async def create_task(
    payload: TaskCreate,
    current_user: User = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
) -> ApiResponse[TaskResponse]:
    """Create a new task owned by the authenticated user.

    Args:
        payload (TaskCreate): The task creation payload.
        current_user (User): The authenticated user, resolved from the
            bearer token.
        service (TaskService): Injected task service.

    Returns:
        ApiResponse[TaskResponse]: The newly created task.

    Raises:
        NotFoundException: Translated to HTTP 404 if ``category_id``
            does not refer to a category owned by this user.

    Example:
        >>> await create_task(TaskCreate(title="Write report", category_id=cat_id), current_user, service)
    """
    task = await service.create_task(current_user.id, payload)
    return success_response(data=TaskResponse.model_validate(task), message=Message.TASK_CREATED)


@router.get(
    "",
    response_model=ApiResponse[list[TaskResponse]],
    summary="List the current user's tasks",
    description="Supports filtering by status/priority/category, title search, sorting, and pagination.",
)
async def list_tasks(
    status_filter: TaskStatus | None = Query(
        default=None, alias="status", description="Filter by task status."
    ),
    priority_filter: TaskPriority | None = Query(
        default=None, alias="priority", description="Filter by task priority."
    ),
    category_id: UUID | None = Query(default=None, description="Filter by category id."),
    search: str | None = Query(
        default=None,
        max_length=200,
        description="Case-insensitive substring search on the task title.",
    ),
    sort_by: SortByField = Query(default="created_at", description="Field to sort results by."),
    sort_order: SortOrder = Query(default="desc", description="Sort direction."),
    pagination: PaginationParams = Depends(get_pagination_params),
    current_user: User = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
) -> ApiResponse[list[TaskResponse]]:
    """List the authenticated user's tasks with filtering, search, sorting, and pagination.

    Args:
        status_filter (TaskStatus | None): Optional status filter (query
            param name: ``status``).
        priority_filter (TaskPriority | None): Optional priority filter
            (query param name: ``priority``).
        category_id (UUID | None): Optional category filter.
        search (str | None): Optional case-insensitive title search term.
        sort_by (SortByField): The column to sort by.
        sort_order (SortOrder): "asc" or "desc".
        pagination (PaginationParams): The validated page/page_size.
        current_user (User): The authenticated user, resolved from the
            bearer token.
        service (TaskService): Injected task service.

    Returns:
        ApiResponse[list[TaskResponse]]: The matching page of tasks, with
        ``meta`` populated with pagination details.

    Raises:
        None.

    Example:
        >>> await list_tasks(status_filter=TaskStatus.PENDING, ...)
    """
    items, total = await service.list_tasks(
        current_user.id,
        status=status_filter,
        priority=priority_filter,
        category_id=category_id,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
        page=pagination.page,
        page_size=pagination.page_size,
    )
    data = [TaskResponse.model_validate(task) for task in items]
    meta = build_pagination_meta(pagination.page, pagination.page_size, total)
    return success_response(data=data, message=Message.TASKS_FETCHED, meta=meta)


@router.get(
    "/{task_id}",
    response_model=ApiResponse[TaskResponse],
    summary="Get a task by id",
    responses={404: {"description": "Task not found."}},
)
async def get_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
) -> ApiResponse[TaskResponse]:
    """Fetch a single task owned by the authenticated user.

    Args:
        task_id (UUID): The task's primary key.
        current_user (User): The authenticated user, resolved from the
            bearer token.
        service (TaskService): Injected task service.

    Returns:
        ApiResponse[TaskResponse]: The matching task.

    Raises:
        NotFoundException: Translated to HTTP 404 if the task does not
            exist or is owned by another user.

    Example:
        >>> await get_task(task_id, current_user, service)
    """
    task = await service.get_task(task_id, current_user.id)
    return success_response(data=TaskResponse.model_validate(task), message=Message.TASK_FETCHED)


@router.patch(
    "/{task_id}",
    response_model=ApiResponse[TaskResponse],
    summary="Partially update a task",
    responses={404: {"description": "Task or new category not found."}},
)
async def update_task(
    task_id: UUID,
    payload: TaskUpdate,
    current_user: User = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
) -> ApiResponse[TaskResponse]:
    """Partially update a task owned by the authenticated user.

    Args:
        task_id (UUID): The task's primary key.
        payload (TaskUpdate): The fields to update; unset fields are
            left unchanged.
        current_user (User): The authenticated user, resolved from the
            bearer token.
        service (TaskService): Injected task service.

    Returns:
        ApiResponse[TaskResponse]: The updated task.

    Raises:
        NotFoundException: Translated to HTTP 404 if the task does not
            exist/is not owned by this user, or if a new
            ``category_id`` does not refer to a category owned by this
            user.

    Example:
        >>> await update_task(task_id, TaskUpdate(status=TaskStatus.COMPLETED), current_user, service)
    """
    task = await service.update_task(task_id, current_user.id, payload)
    return success_response(data=TaskResponse.model_validate(task), message=Message.TASK_UPDATED)


@router.delete(
    "/{task_id}",
    response_model=ApiResponse[None],
    summary="Delete a task",
    responses={404: {"description": "Task not found."}},
)
async def delete_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
) -> ApiResponse[None]:
    """Delete a task owned by the authenticated user.

    Args:
        task_id (UUID): The task's primary key.
        current_user (User): The authenticated user, resolved from the
            bearer token.
        service (TaskService): Injected task service.

    Returns:
        ApiResponse[None]: A confirmation message with no payload.

    Raises:
        NotFoundException: Translated to HTTP 404 if the task does not
            exist or is owned by another user.

    Example:
        >>> await delete_task(task_id, current_user, service)
    """
    await service.delete_task(task_id, current_user.id)
    return success_response(data=None, message=Message.TASK_DELETED)
