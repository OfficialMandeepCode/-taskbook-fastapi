"""
Module: app.dependencies.pagination

Purpose:
    Provide a single, reusable pagination query-parameter dependency so
    every list endpoint accepts ``page``/``page_size`` consistently and
    within the same bounds.

Responsibilities:
    - Declare ``page`` (1-indexed) and ``page_size`` (bounded by the
      configured default/maximum) as validated query parameters.

Usage:
    from fastapi import Depends
    from app.dependencies.pagination import PaginationParams, get_pagination_params

    @router.get("/tasks")
    async def list_tasks(pagination: PaginationParams = Depends(get_pagination_params)):
        ...

Example:
    >>> from app.dependencies.pagination import get_pagination_params
    >>> callable(get_pagination_params)
    True

Dependencies:
    - fastapi.Query.
    - app.core.config: default/maximum page size settings.

Notes:
    - The maximum allowed ``page_size`` is read from
      ``Settings.pagination_max_page_size`` at import time; because
      settings are cached, this matches the value the rest of the
      application uses.

Author:
    TODO: Assign author name <author@example.com>
"""

from fastapi import Query
from pydantic import BaseModel

from app.core.config import get_settings

_settings = get_settings()


class PaginationParams(BaseModel):
    """Validated pagination parameters for a list endpoint.

    Usage example:
        >>> PaginationParams(page=1, page_size=20)
    """

    page: int
    page_size: int


def get_pagination_params(
    page: int = Query(default=1, ge=1, description="1-indexed page number."),
    page_size: int = Query(
        default=_settings.pagination_default_page_size,
        ge=1,
        le=_settings.pagination_max_page_size,
        description="Number of items to return per page.",
    ),
) -> PaginationParams:
    """Build validated pagination parameters from query string values.

    Args:
        page (int): The requested 1-indexed page number.
        page_size (int): The requested number of items per page.

    Returns:
        PaginationParams: The validated pagination parameters.

    Raises:
        None. FastAPI/Pydantic reject out-of-range values before this
            function body runs, via the ``ge``/``le`` bounds on
            ``Query``.

    Example:
        >>> get_pagination_params(page=2, page_size=10)
        PaginationParams(page=2, page_size=10)
    """
    return PaginationParams(page=page, page_size=page_size)
