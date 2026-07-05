"""
Module: app.routers.category_router

Purpose:
    Expose CRUD endpoints for the authenticated user's own categories.

Responsibilities:
    - Require authentication via ``get_current_user`` on every route.
    - Delegate all business logic to ``CategoryService``.
    - Wrap every response in the generic ``ApiResponse`` envelope.

Usage:
    from app.routers.category_router import router as category_router
    app.include_router(category_router, prefix=settings.api_v1_prefix)

Example:
    POST   {api_v1_prefix}/categories        {"name": "Work"}
    GET    {api_v1_prefix}/categories
    GET    {api_v1_prefix}/categories/{id}
    PUT    {api_v1_prefix}/categories/{id}   {"name": "Personal"}
    DELETE {api_v1_prefix}/categories/{id}

Dependencies:
    - app.dependencies.auth.get_current_user.
    - app.dependencies.providers.get_category_service.
    - app.services.category_service.CategoryService.

Notes:
    - Every route scopes reads/writes to ``current_user.id``; there is no
      way to address another user's category, even by guessing its id.

Author:
    TODO: Assign author name <author@example.com>
"""

from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.constants import ApiTag, Message
from app.dependencies.auth import get_current_user
from app.dependencies.providers import get_category_service
from app.models.user import User
from app.schemas.category import CategoryCreate, CategoryResponse, CategoryUpdate
from app.schemas.response import ApiResponse, success_response
from app.services.category_service import CategoryService

router = APIRouter(prefix="/categories", tags=[ApiTag.CATEGORIES])


@router.post(
    "",
    response_model=ApiResponse[CategoryResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a category",
    responses={409: {"description": "A category with this name already exists for this user."}},
)
async def create_category(
    payload: CategoryCreate,
    current_user: User = Depends(get_current_user),
    service: CategoryService = Depends(get_category_service),
) -> ApiResponse[CategoryResponse]:
    """Create a new category owned by the authenticated user.

    Args:
        payload (CategoryCreate): The category creation payload.
        current_user (User): The authenticated user, resolved from the
            bearer token.
        service (CategoryService): Injected category service.

    Returns:
        ApiResponse[CategoryResponse]: The newly created category.

    Raises:
        DuplicateEntryException: Translated to HTTP 409 if the name is
            already used by this user.

    Example:
        >>> await create_category(CategoryCreate(name="Work"), current_user, service)
    """
    category = await service.create_category(current_user.id, payload)
    return success_response(
        data=CategoryResponse.model_validate(category), message=Message.CATEGORY_CREATED
    )


@router.get(
    "",
    response_model=ApiResponse[list[CategoryResponse]],
    summary="List the current user's categories",
)
async def list_categories(
    current_user: User = Depends(get_current_user),
    service: CategoryService = Depends(get_category_service),
) -> ApiResponse[list[CategoryResponse]]:
    """List every category owned by the authenticated user.

    Args:
        current_user (User): The authenticated user, resolved from the
            bearer token.
        service (CategoryService): Injected category service.

    Returns:
        ApiResponse[list[CategoryResponse]]: All categories owned by the
        caller, sorted by name.

    Raises:
        None.

    Example:
        >>> await list_categories(current_user, service)
    """
    categories = await service.list_categories(current_user.id)
    data = [CategoryResponse.model_validate(category) for category in categories]
    return success_response(data=data, message=Message.CATEGORIES_FETCHED)


@router.get(
    "/{category_id}",
    response_model=ApiResponse[CategoryResponse],
    summary="Get a category by id",
    responses={404: {"description": "Category not found."}},
)
async def get_category(
    category_id: UUID,
    current_user: User = Depends(get_current_user),
    service: CategoryService = Depends(get_category_service),
) -> ApiResponse[CategoryResponse]:
    """Fetch a single category owned by the authenticated user.

    Args:
        category_id (UUID): The category's primary key.
        current_user (User): The authenticated user, resolved from the
            bearer token.
        service (CategoryService): Injected category service.

    Returns:
        ApiResponse[CategoryResponse]: The matching category.

    Raises:
        NotFoundException: Translated to HTTP 404 if the category does
            not exist or is owned by another user.

    Example:
        >>> await get_category(category_id, current_user, service)
    """
    category = await service.get_category(category_id, current_user.id)
    return success_response(
        data=CategoryResponse.model_validate(category), message=Message.CATEGORY_FETCHED
    )


@router.put(
    "/{category_id}",
    response_model=ApiResponse[CategoryResponse],
    summary="Update a category",
    responses={
        404: {"description": "Category not found."},
        409: {"description": "A category with the new name already exists for this user."},
    },
)
async def update_category(
    category_id: UUID,
    payload: CategoryUpdate,
    current_user: User = Depends(get_current_user),
    service: CategoryService = Depends(get_category_service),
) -> ApiResponse[CategoryResponse]:
    """Partially update a category owned by the authenticated user.

    Args:
        category_id (UUID): The category's primary key.
        payload (CategoryUpdate): The fields to update.
        current_user (User): The authenticated user, resolved from the
            bearer token.
        service (CategoryService): Injected category service.

    Returns:
        ApiResponse[CategoryResponse]: The updated category.

    Raises:
        NotFoundException: Translated to HTTP 404 if the category does
            not exist or is owned by another user.
        DuplicateEntryException: Translated to HTTP 409 if renaming
            collides with another category owned by this user.

    Example:
        >>> await update_category(category_id, CategoryUpdate(name="Personal"), current_user, service)
    """
    category = await service.update_category(category_id, current_user.id, payload)
    return success_response(
        data=CategoryResponse.model_validate(category), message=Message.CATEGORY_UPDATED
    )


@router.delete(
    "/{category_id}",
    response_model=ApiResponse[None],
    summary="Delete a category",
    responses={
        404: {"description": "Category not found."},
        422: {"description": "The category still has tasks assigned to it."},
    },
)
async def delete_category(
    category_id: UUID,
    current_user: User = Depends(get_current_user),
    service: CategoryService = Depends(get_category_service),
) -> ApiResponse[None]:
    """Delete a category owned by the authenticated user.

    Args:
        category_id (UUID): The category's primary key.
        current_user (User): The authenticated user, resolved from the
            bearer token.
        service (CategoryService): Injected category service.

    Returns:
        ApiResponse[None]: A confirmation message with no payload.

    Raises:
        NotFoundException: Translated to HTTP 404 if the category does
            not exist or is owned by another user.
        BusinessRuleViolationException: Translated to HTTP 422 if tasks
            are still filed under this category.

    Example:
        >>> await delete_category(category_id, current_user, service)
    """
    await service.delete_category(category_id, current_user.id)
    return success_response(data=None, message=Message.CATEGORY_DELETED)
