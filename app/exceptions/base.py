"""
Module: app.exceptions.base

Purpose:
    Define the application-wide exception hierarchy used by services and
    repositories to signal well-known failure conditions, decoupled from
    any specific HTTP framework response object.

Responsibilities:
    - Provide a single ``AppException`` base class carrying an HTTP
      status code, a machine-readable error code, and a human-readable
      message.
    - Provide concrete subclasses for the recurring failure categories
      the spec calls out: not found, duplicate entry, authentication
      failure, authorization failure, and business rule violation.

Usage:
    from app.exceptions.base import NotFoundException, DuplicateEntryException

    def get_task_or_raise(task):
        if task is None:
            raise NotFoundException(message="Task not found.")

Example:
    >>> from app.exceptions.base import DuplicateEntryException
    >>> exc = DuplicateEntryException(message="Email already registered.")
    >>> exc.status_code, exc.error_code
    (409, 'DUPLICATE_ENTRY')

Dependencies:
    - None (pure Python; intentionally has no FastAPI/Starlette import so
      it can be raised from any layer, including repositories).

Notes:
    - Services and repositories should raise these exceptions instead of
      returning ``None``/``False`` sentinels or raising raw
      ``HTTPException``; the handlers in ``app.exceptions.handlers``
      are the only place that translates them into HTTP responses.

Author:
    TODO: Assign author name <author@example.com>
"""


class AppException(Exception):
    """Base class for all application-raised, handled exceptions.

    Purpose:
        Carry enough structured information (status code, error code,
        message) for the global exception handler to build a consistent
        JSON error response without inspecting exception subtypes.

    Responsibilities:
        - Store the HTTP status code that should be returned to the
          client.
        - Store a stable, machine-readable error code for API consumers
          that want to branch on error type programmatically.

    Usage example:
        >>> raise AppException(message="Something went wrong.", status_code=400)
    """

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        error_code: str = "APP_ERROR",
    ) -> None:
        """Initialize the exception with its HTTP-facing metadata.

        Args:
            message (str): Human-readable message safe to show to API
                consumers.
            status_code (int): The HTTP status code the exception
                handler should respond with.
            error_code (str): A stable, machine-readable identifier for
                this error category.

        Returns:
            None.

        Raises:
            None.
        """
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(message)


class NotFoundException(AppException):
    """Raised when a requested resource does not exist or is not owned by the caller."""

    def __init__(self, message: str = "Resource not found.") -> None:
        super().__init__(message=message, status_code=404, error_code="NOT_FOUND")


class DuplicateEntryException(AppException):
    """Raised when a create/update operation would violate a uniqueness constraint."""

    def __init__(self, message: str = "Resource already exists.") -> None:
        super().__init__(message=message, status_code=409, error_code="DUPLICATE_ENTRY")


class AuthenticationException(AppException):
    """Raised when credentials or a bearer token are missing, invalid, or expired."""

    def __init__(self, message: str = "Authentication failed.") -> None:
        super().__init__(message=message, status_code=401, error_code="AUTHENTICATION_FAILED")


class AuthorizationException(AppException):
    """Raised when an authenticated user attempts to access a resource they do not own."""

    def __init__(self, message: str = "You do not have permission to perform this action.") -> None:
        super().__init__(message=message, status_code=403, error_code="AUTHORIZATION_FAILED")


class BusinessRuleViolationException(AppException):
    """Raised when a request is well-formed but violates a domain/business rule."""

    def __init__(self, message: str = "Business rule violation.") -> None:
        super().__init__(message=message, status_code=422, error_code="BUSINESS_RULE_VIOLATION")


class DatabaseOperationException(AppException):
    """Raised when an unexpected database error occurs at the repository layer."""

    def __init__(self, message: str = "A database error occurred.") -> None:
        super().__init__(message=message, status_code=500, error_code="DATABASE_ERROR")
