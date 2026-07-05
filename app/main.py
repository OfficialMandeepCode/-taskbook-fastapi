"""
Module: app.main

Purpose:
    Assemble the FastAPI application: configuration, logging, database
    lifecycle, middleware, exception handlers, routers, and the health
    check endpoint. This is the single entrypoint uvicorn/gunicorn load.

Responsibilities:
    - Build the ``FastAPI`` instance via an ``create_app`` factory so
      tests can construct fresh app instances if ever needed.
    - Configure logging once, at process startup, via a lifespan handler.
    - Register CORS, request logging, and response timing middleware.
    - Register the centralized exception handlers.
    - Mount every router under the configured API version prefix.
    - Expose an unauthenticated ``/health`` endpoint for liveness probes.

Usage:
    Run directly with uvicorn:
        uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

    Or via the Dockerfile/docker-compose, which invoke the same target.

Example:
    >>> from app.main import app
    >>> app.title
    'TaskBook API'

Dependencies:
    - fastapi, starlette (CORSMiddleware).
    - app.core.config, app.core.logging.
    - app.database.session (engine, disposed on shutdown).
    - app.middleware.*, app.exceptions.handlers, app.routers.*.

Notes:
    - Middleware registered later via ``add_middleware`` executes earlier
      on the request path (Starlette wraps in reverse order); the
      ordering below places ``RequestLoggingMiddleware`` outermost so it
      captures the full request lifetime, including CORS handling.

Author:
    TODO: Assign author name <author@example.com>
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from app import __version__
from app.core.config import get_settings
from app.core.constants import ApiTag
from app.core.logging import configure_logging, get_logger
from app.database.session import engine
from app.exceptions.handlers import register_exception_handlers
from app.middleware.logging_middleware import RequestLoggingMiddleware
from app.middleware.timing_middleware import TimingMiddleware
from app.routers.auth_router import router as auth_router
from app.routers.category_router import router as category_router
from app.routers.task_router import router as task_router
from app.routers.user_router import router as user_router
from app.schemas.response import ApiResponse, success_response

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """Run startup/shutdown logic around the application's lifetime.

    Args:
        _app (FastAPI): The application instance (unused; required by
            the lifespan protocol).

    Yields:
        None. Control returns to the caller while the application serves
        requests; code after the ``yield`` runs on shutdown.

    Raises:
        None.

    Example:
        >>> app = FastAPI(lifespan=lifespan)
    """
    configure_logging()
    logger = get_logger(__name__)
    logger.info("Starting %s (env=%s)", settings.app_name, settings.app_env)

    yield

    logger.info("Shutting down %s", settings.app_name)
    await engine.dispose()


def create_app() -> FastAPI:
    """Build and fully configure the FastAPI application instance.

    Args:
        None.

    Returns:
        FastAPI: The configured application, ready to be served.

    Raises:
        None.

    Example:
        >>> app = create_app()
        >>> app.title
        'TaskBook API'
    """
    application = FastAPI(
        title=settings.app_name,
        description=(
            "A production-ready REST API for managing personal tasks, "
            "categories, and authenticated user accounts."
        ),
        version=__version__,
        lifespan=lifespan,
        debug=settings.debug,
    )

    # Middleware: added innermost-first. Starlette executes middleware in
    # reverse registration order, so RequestLoggingMiddleware (added last)
    # wraps everything else, including CORS handling.
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(TimingMiddleware)
    application.add_middleware(RequestLoggingMiddleware)

    register_exception_handlers(application)

    application.include_router(auth_router, prefix=settings.api_v1_prefix)
    application.include_router(user_router, prefix=settings.api_v1_prefix)
    application.include_router(task_router, prefix=settings.api_v1_prefix)
    application.include_router(category_router, prefix=settings.api_v1_prefix)

    @application.get(
        "/health",
        response_model=ApiResponse[dict],
        summary="Liveness/readiness health check",
        tags=[ApiTag.HEALTH],
    )
    async def health_check() -> ApiResponse[dict]:
        """Report basic application health for load balancers/orchestrators.

        Args:
            None.

        Returns:
            ApiResponse[dict]: A payload with the application name,
            version, and environment. Does not check downstream
            dependencies (e.g. the database); it only confirms the
            process is running and serving requests.

        Raises:
            None.

        Example:
            >>> await health_check()
        """
        return success_response(
            data={
                "app_name": settings.app_name,
                "version": __version__,
                "environment": settings.app_env,
            },
            message="Service is healthy.",
        )

    return application


app = create_app()
