"""
Module: tests.conftest

Purpose:
    Provide the shared pytest fixtures for the test suite: an isolated
    in-memory SQLite database (schema created/dropped per test), an
    async HTTP client wired to the FastAPI app via ASGI transport (no
    real network socket), and convenience fixtures for a registered user
    and its authentication headers.

Responsibilities:
    - Force required environment variables (``DATABASE_URL``,
      ``JWT_SECRET_KEY``) to test-safe values BEFORE any ``app.*`` module
      is imported, since ``app.core.config.get_settings()`` is evaluated
      at import time in several modules.
    - Override the ``get_db`` dependency so every request during a test
      uses the isolated SQLite test database instead of the real
      PostgreSQL connection the app would use outside of tests.
    - Recreate the schema before every test function and drop it
      afterward, so tests never leak state into one another.

Usage:
    Fixtures declared here (``client``, ``registered_user``,
    ``auth_headers``) are automatically available to every test module
    in this directory; no explicit import is required.

Example:
    async def test_example(client):
        response = await client.get("/health")
        assert response.status_code == 200

Dependencies:
    - pytest, pytest-asyncio, httpx, aiosqlite.
    - app.main, app.database.base, app.dependencies.database.

Notes:
    - SQLite requires ``PRAGMA foreign_keys=ON`` per connection to
      enforce foreign key constraints; this is enabled via a
      ``connect`` event listener on the test engine.
    - ``StaticPool`` is required for an in-memory SQLite database so
      every connection made during a test shares the same database
      instead of each getting its own empty one.

Author:
    TODO: Assign author name <author@example.com>
"""

import os
from collections.abc import AsyncGenerator

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-unit-tests-only-do-not-use-in-prod")
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("DEBUG", "true")

import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import event  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool  # noqa: E402

import app.models  # noqa: E402,F401  (side effect: registers all tables)
from app.database.base import Base  # noqa: E402
from app.dependencies.database import get_db  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402

test_engine = create_async_engine(
    "sqlite+aiosqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(test_engine.sync_engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """Enable foreign key constraint enforcement on each new SQLite connection.

    Args:
        dbapi_connection: The raw DB-API connection SQLAlchemy just opened.
        _connection_record: Unused connection pool bookkeeping record.

    Returns:
        None.

    Raises:
        None.
    """
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestSessionLocal = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)


async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield a session bound to the isolated in-memory test database.

    Args:
        None.

    Yields:
        AsyncSession: A session for the current test request.

    Raises:
        Exception: Re-raised after rollback, mirroring the production
            ``get_db`` dependency's semantics.
    """
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


fastapi_app.dependency_overrides[get_db] = _override_get_db


@pytest_asyncio.fixture(autouse=True)
async def _prepare_database() -> AsyncGenerator[None, None]:
    """Create all tables before a test and drop them afterward.

    Args:
        None.

    Yields:
        None.

    Raises:
        None.
    """
    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    yield

    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Provide an async HTTP client wired directly to the ASGI app.

    Args:
        None.

    Yields:
        AsyncClient: An httpx client that dispatches requests straight
        into the FastAPI app, with no real network socket involved.

    Raises:
        None.
    """
    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as async_client:
        yield async_client


@pytest_asyncio.fixture
async def registered_user(client: AsyncClient) -> dict:
    """Register a fresh test user and return the credentials used.

    Args:
        client (AsyncClient): The test HTTP client.

    Returns:
        dict: The email/password/full_name payload the user was
        registered with.

    Raises:
        AssertionError: If registration does not return HTTP 201.
    """
    payload = {
        "email": "alice@example.com",
        "password": "Str0ngPass!1",
        "full_name": "Alice Example",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201, response.text
    return payload


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient, registered_user: dict) -> dict:
    """Log in the registered test user and return bearer auth headers.

    Args:
        client (AsyncClient): The test HTTP client.
        registered_user (dict): The credentials fixture registered above.

    Returns:
        dict: An ``{"Authorization": "Bearer <token>"}`` header mapping.

    Raises:
        AssertionError: If login does not return HTTP 200.
    """
    response = await client.post(
        "/api/v1/auth/login",
        data={
            "username": registered_user["email"],
            "password": registered_user["password"],
        },
    )
    assert response.status_code == 200, response.text
    token = response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}
