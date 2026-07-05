"""
Module: app.dependencies.providers

Purpose:
    Provide the dependency-injection factory functions that build each
    repository and service, bound to the current request's database
    session, so routers can depend directly on a ready-to-use service.

Responsibilities:
    - Build one repository instance per repository type, from the
      request-scoped session (``Depends(get_db)``).
    - Build one service instance per service type, composed from the
      repositories it needs.

Usage:
    from fastapi import Depends
    from app.dependencies.providers import get_task_service
    from app.services.task_service import TaskService

    @router.post("/tasks")
    async def create_task(service: TaskService = Depends(get_task_service)):
        ...

Example:
    >>> from app.dependencies.providers import get_task_service
    >>> callable(get_task_service)
    True

Dependencies:
    - app.dependencies.database.get_db.
    - app.repositories.*, app.services.*.

Notes:
    - FastAPI resolves each ``Depends()`` at most once per request, so
      requesting ``get_task_service`` and ``get_category_service`` in the
      same endpoint still shares one underlying database session/
      transaction, because both ultimately depend on the same
      ``get_db`` call.

Author:
    TODO: Assign author name <author@example.com>
"""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.database import get_db
from app.repositories.category_repository import CategoryRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.category_service import CategoryService
from app.services.task_service import TaskService
from app.services.user_service import UserService


def get_user_repository(session: AsyncSession = Depends(get_db)) -> UserRepository:
    """Build a ``UserRepository`` bound to the current request's session.

    Args:
        session (AsyncSession): The request-scoped database session.

    Returns:
        UserRepository: A repository ready to query/persist users.

    Raises:
        None.
    """
    return UserRepository(session)


def get_task_repository(session: AsyncSession = Depends(get_db)) -> TaskRepository:
    """Build a ``TaskRepository`` bound to the current request's session.

    Args:
        session (AsyncSession): The request-scoped database session.

    Returns:
        TaskRepository: A repository ready to query/persist tasks.

    Raises:
        None.
    """
    return TaskRepository(session)


def get_category_repository(session: AsyncSession = Depends(get_db)) -> CategoryRepository:
    """Build a ``CategoryRepository`` bound to the current request's session.

    Args:
        session (AsyncSession): The request-scoped database session.

    Returns:
        CategoryRepository: A repository ready to query/persist categories.

    Raises:
        None.
    """
    return CategoryRepository(session)


def get_refresh_token_repository(
    session: AsyncSession = Depends(get_db),
) -> RefreshTokenRepository:
    """Build a ``RefreshTokenRepository`` bound to the current request's session.

    Args:
        session (AsyncSession): The request-scoped database session.

    Returns:
        RefreshTokenRepository: A repository ready to query/persist
        refresh token records.

    Raises:
        None.
    """
    return RefreshTokenRepository(session)


def get_auth_service(
    user_repository: UserRepository = Depends(get_user_repository),
    refresh_token_repository: RefreshTokenRepository = Depends(get_refresh_token_repository),
) -> AuthService:
    """Build an ``AuthService`` composed from its required repositories.

    Args:
        user_repository (UserRepository): Injected user repository.
        refresh_token_repository (RefreshTokenRepository): Injected
            refresh token repository.

    Returns:
        AuthService: A ready-to-use authentication service.

    Raises:
        None.
    """
    return AuthService(user_repository, refresh_token_repository)


def get_user_service(
    user_repository: UserRepository = Depends(get_user_repository),
    refresh_token_repository: RefreshTokenRepository = Depends(get_refresh_token_repository),
) -> UserService:
    """Build a ``UserService`` composed from its required repositories.

    Args:
        user_repository (UserRepository): Injected user repository.
        refresh_token_repository (RefreshTokenRepository): Injected
            refresh token repository, used to revoke sessions on
            password change.

    Returns:
        UserService: A ready-to-use user profile/password service.

    Raises:
        None.
    """
    return UserService(user_repository, refresh_token_repository)


def get_task_service(
    task_repository: TaskRepository = Depends(get_task_repository),
    category_repository: CategoryRepository = Depends(get_category_repository),
) -> TaskService:
    """Build a ``TaskService`` composed from its required repositories.

    Args:
        task_repository (TaskRepository): Injected task repository.
        category_repository (CategoryRepository): Injected category
            repository, used to validate ``category_id`` ownership.

    Returns:
        TaskService: A ready-to-use task service.

    Raises:
        None.
    """
    return TaskService(task_repository, category_repository)


def get_category_service(
    category_repository: CategoryRepository = Depends(get_category_repository),
    task_repository: TaskRepository = Depends(get_task_repository),
) -> CategoryService:
    """Build a ``CategoryService`` composed from its required repositories.

    Args:
        category_repository (CategoryRepository): Injected category
            repository.
        task_repository (TaskRepository): Injected task repository,
            used to block deletion of an in-use category.

    Returns:
        CategoryService: A ready-to-use category service.

    Raises:
        None.
    """
    return CategoryService(category_repository, task_repository)
