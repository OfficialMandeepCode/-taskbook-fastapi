"""
Module: app.utils

Purpose:
    Package containing small, stateless helper functions shared across
    layers that don't belong to any single domain (pagination math,
    timezone-aware datetimes).

Responsibilities:
    - Provide ``build_pagination_meta`` for turning a total row count into
      a ``PaginationMeta`` schema.
    - Provide ``utc_now`` as the single source of "the current time" used
      across the codebase, so every timestamp is timezone-aware and UTC.

Usage:
    from app.utils.pagination_utils import build_pagination_meta
    from app.utils.datetime_utils import utc_now

Example:
    >>> from app.utils.pagination_utils import build_pagination_meta
    >>> build_pagination_meta(page=1, page_size=20, total_items=42).total_pages
    3

Dependencies:
    - app.schemas.response.PaginationMeta.

Notes:
    - Keep this package free of business rules; if a helper starts
      encoding a domain decision, it belongs in ``app.services`` instead.

Author:
    TODO: Assign author name <author@example.com>
"""
