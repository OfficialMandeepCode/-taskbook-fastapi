"""
Module: app.utils.pagination_utils

Purpose:
    Convert a raw total-row count into the ``PaginationMeta`` schema
    embedded in list-endpoint responses.

Responsibilities:
    - Compute the total number of pages from ``total_items`` and
      ``page_size``, rounding up so a partially-filled last page still
      counts as one page.

Usage:
    from app.utils.pagination_utils import build_pagination_meta

    meta = build_pagination_meta(page=1, page_size=20, total_items=45)

Example:
    >>> from app.utils.pagination_utils import build_pagination_meta
    >>> build_pagination_meta(page=1, page_size=20, total_items=45).total_pages
    3

Dependencies:
    - app.schemas.response.PaginationMeta.

Notes:
    - When ``total_items`` is 0, ``total_pages`` is reported as 0 rather
      than 1, so an empty result set doesn't imply a phantom page.

Author:
    TODO: Assign author name <author@example.com>
"""

import math

from app.schemas.response import PaginationMeta


def build_pagination_meta(page: int, page_size: int, total_items: int) -> PaginationMeta:
    """Build pagination metadata from the current page and total row count.

    Args:
        page (int): The 1-indexed page number that was requested.
        page_size (int): The number of items requested per page.
        total_items (int): The total number of rows matching the query,
            ignoring pagination.

    Returns:
        PaginationMeta: The computed pagination metadata.

    Raises:
        None.

    Example:
        >>> build_pagination_meta(page=2, page_size=10, total_items=25)
        PaginationMeta(page=2, page_size=10, total_items=25, total_pages=3)
    """
    total_pages = math.ceil(total_items / page_size) if total_items else 0
    return PaginationMeta(
        page=page,
        page_size=page_size,
        total_items=total_items,
        total_pages=total_pages,
    )
