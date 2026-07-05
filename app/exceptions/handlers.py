"""
Module: app.exceptions.handlers

Purpose:
    Register a single set of FastAPI exception handlers that translate
    every error condition (application exceptions, Pydantic validation
    errors, framework HTTP errors, and unexpected exceptions) into the
    same ``ErrorResponse`` JSON envelope.

Responsibilities:
    - Map ``app.exceptions.base.AppException`` subclasses to their
      declared HTTP status code and error code.
    - Map ``RequestValidationError`` to a 422 response listing every
      failing field.
    - Map framework ``HTTPException``s (e.g. 404 route not found, 405
      method not allowed) to the same envelope shape.
    - Catch any remaining, unanticipated exception, log it with a full
      traceback server-side, and return a generic 500 response that
      never leaks internals to the client.

Usage:
    from fastapi import FastAPI
    from app.exceptions.handlers import register_exception_handlers

    app = FastAPI()
    register_exception_handlers(app)

Example:
    >>> from fastapi import FastAPI
    >>> app = FastAPI()
    >>> register_exception_handlers(app)

Dependencies:
    - fastapi / starlette: Request, exception types, JSONResponse.
    - app.exceptions.base: the AppException hierarchy.
    - app.schemas.response: ErrorResponse, ErrorDetail.
    - app.core.logging: structured logging of the underlying failure.

Notes:
    - This is the ONLY place in the codebase that should ever return a
      raw ``JSONResponse`` for an error; every other layer raises typed
      exceptions and lets these handlers do the translation.

Author:
    TODO: Assign author name <author@example.com>
"""

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import get_logger
from app.exceptions.base import (
    AppException,
    AuthenticationException,
    AuthorizationException,
)
from app.schemas.response import ErrorDetail, ErrorResponse

logger = get_logger(__name__)


async def _handle_app_exception(request: Request, exc: AppException) -> JSONResponse:
    """Translate a raised ``AppException`` into the standard error envelope.

    Args:
        request (Request): The incoming request, used only for logging
            context (method and path).
        exc (AppException): The application exception raised by a
            service or repository.

    Returns:
        JSONResponse: The error envelope, using ``exc.status_code``.

    Raises:
        None.

    Example:
        >>> # Registered via app.add_exception_handler(AppException, _handle_app_exception)
    """
    log_context = f"{request.method} {request.url.path} -> {exc.error_code}: {exc.message}"
    if isinstance(exc, AuthenticationException | AuthorizationException):
        logger.warning(log_context)
    else:
        logger.info(log_context)

    envelope = ErrorResponse(message=exc.message, error_code=exc.error_code)
    return JSONResponse(status_code=exc.status_code, content=envelope.model_dump())


async def _handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Translate a Pydantic/FastAPI request validation error into the standard envelope.

    Args:
        request (Request): The incoming request, used only for logging
            context.
        exc (RequestValidationError): The validation error raised by
            FastAPI while parsing the request.

    Returns:
        JSONResponse: A 422 response with one ``ErrorDetail`` per failing
        field.

    Raises:
        None.

    Example:
        >>> # Registered via app.add_exception_handler(RequestValidationError, _handle_validation_error)
    """
    errors = [
        ErrorDetail(
            field=".".join(str(part) for part in error["loc"][1:]) or None,
            message=error["msg"],
        )
        for error in exc.errors()
    ]
    logger.info("%s %s -> validation failed: %s", request.method, request.url.path, errors)

    envelope = ErrorResponse(
        message="Request validation failed.",
        error_code="VALIDATION_ERROR",
        errors=errors,
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=envelope.model_dump(),
    )


async def _handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Translate a framework-level HTTPException into the standard envelope.

    Args:
        request (Request): The incoming request, used only for logging
            context.
        exc (StarletteHTTPException): The exception raised by
            Starlette/FastAPI itself (e.g. 404 for an unknown route, 405
            for an unsupported method).

    Returns:
        JSONResponse: The error envelope, using ``exc.status_code``.

    Raises:
        None.

    Example:
        >>> # Registered via app.add_exception_handler(StarletteHTTPException, _handle_http_exception)
    """
    logger.info(
        "%s %s -> HTTP %s: %s", request.method, request.url.path, exc.status_code, exc.detail
    )

    envelope = ErrorResponse(
        message=str(exc.detail),
        error_code="HTTP_ERROR",
    )
    return JSONResponse(status_code=exc.status_code, content=envelope.model_dump())


async def _handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all handler for exceptions no other handler matched.

    Args:
        request (Request): The incoming request, used only for logging
            context.
        exc (Exception): The unanticipated exception.

    Returns:
        JSONResponse: A generic 500 response. The exception message and
        traceback are logged server-side but never included in the
        response body.

    Raises:
        None.

    Example:
        >>> # Registered via app.add_exception_handler(Exception, _handle_unexpected_exception)
    """
    logger.exception("%s %s -> unhandled exception", request.method, request.url.path)

    envelope = ErrorResponse(
        message="An unexpected error occurred. Please try again later.",
        error_code="INTERNAL_SERVER_ERROR",
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=envelope.model_dump(),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register every centralized exception handler on the FastAPI app.

    Args:
        app (FastAPI): The application instance to register handlers on.

    Returns:
        None.

    Raises:
        None.

    Example:
        >>> from fastapi import FastAPI
        >>> app = FastAPI()
        >>> register_exception_handlers(app)
    """
    # mypy flags these as incompatible because each handler is typed with its
    # specific exception subclass rather than the generic `Exception` in
    # Starlette's callback signature; this is the standard, safe way to
    # register a typed handler and is exactly what FastAPI's own docs show.
    app.add_exception_handler(AppException, _handle_app_exception)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _handle_validation_error)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, _handle_http_exception)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, _handle_unexpected_exception)
