"""
Module: app.schemas.response

Purpose:
    Define the single, generic response envelope every successful
    endpoint returns, plus the error envelope the centralized exception
    handlers use, so API consumers always parse the same top-level shape.

Responsibilities:
    - Provide ``ApiResponse[T]``, a generic success envelope with
      ``success``, ``message``, ``data``, and optional ``meta``.
    - Provide ``PaginationMeta`` for list endpoints.
    - Provide ``ErrorResponse``/``ErrorDetail`` for the error envelope
      built by ``app.exceptions.handlers``.
    - Provide small factory helpers (``success_response``,
      ``paginated_response``) so routers never hand-build the envelope.

Usage:
    from app.schemas.response import ApiResponse, success_response

    @router.get("/me", response_model=ApiResponse[UserResponse])
    async def get_me(...):
        return success_response(data=user, message=Message.PROFILE_FETCHED)

Example:
    >>> from app.schemas.response import success_response
    >>> envelope = success_response(data={"id": 1}, message="ok")
    >>> envelope["success"]
    True

Dependencies:
    - pydantic v2 (Generic models).

Notes:
    - ``data`` is typed as ``T | None`` because some endpoints (e.g.
      logout, delete) return no payload while still needing the same
      envelope shape.

Author:
    TODO: Assign author name <author@example.com>
"""

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class PaginationMeta(BaseModel):
    """Pagination metadata attached to list-endpoint responses.

    Purpose:
        Tell the client how many items exist in total and where the
        current page sits within that total, without them having to
        infer it from ``len(data)``.

    Usage example:
        >>> PaginationMeta(page=1, page_size=20, total_items=42, total_pages=3)
    """

    page: int
    page_size: int
    total_items: int
    total_pages: int


class ApiResponse(BaseModel, Generic[T]):
    """The generic success envelope returned by every endpoint.

    Purpose:
        Guarantee a single, predictable top-level JSON shape for every
        successful response across the entire API.

    Responsibilities:
        - Carry a human-readable ``message`` describing the outcome.
        - Carry the actual payload in ``data`` (typed per-endpoint via
          ``ApiResponse[SomeSchema]``).
        - Optionally carry ``meta`` (e.g. pagination) alongside ``data``.

    Usage example:
        >>> ApiResponse[str](message="ok", data="hello")
    """

    model_config = ConfigDict(from_attributes=True)

    success: bool = True
    message: str
    data: T | None = None
    meta: PaginationMeta | None = None


class ErrorDetail(BaseModel):
    """A single field-level or general error detail.

    Purpose:
        Let validation errors point at the offending field while generic
        business errors omit ``field`` entirely.

    Usage example:
        >>> ErrorDetail(field="email", message="value is not a valid email address")
    """

    field: str | None = None
    message: str


class ErrorResponse(BaseModel):
    """The generic error envelope returned by the centralized exception handlers.

    Purpose:
        Guarantee a single, predictable error shape regardless of whether
        the failure came from validation, authentication, authorization,
        a business rule, or an unexpected server error.

    Usage example:
        >>> ErrorResponse(message="Task not found.", error_code="NOT_FOUND")
    """

    success: bool = False
    message: str
    error_code: str
    errors: list[ErrorDetail] | None = None


def success_response(
    data: T | None = None,
    message: str = "Success.",
    meta: PaginationMeta | None = None,
) -> ApiResponse[T]:
    """Build a populated ``ApiResponse`` for a router to return.

    Args:
        data (T | None): The payload to embed under ``data``.
        message (str): The human-readable success message.
        meta (PaginationMeta | None): Optional pagination metadata for
            list endpoints.

    Returns:
        ApiResponse[T]: The populated response envelope.

    Raises:
        None.

    Example:
        >>> success_response(data={"id": 1}, message="Task fetched successfully.")
    """
    return ApiResponse[T](success=True, message=message, data=data, meta=meta)
