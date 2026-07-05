"""
Module: tests.test_health

Purpose:
    Verify the unauthenticated health-check endpoint responds correctly,
    as a basic smoke test that the ASGI app boots and routes requests.

Responsibilities:
    - Assert ``GET /health`` returns HTTP 200 with the generic success
      envelope populated.

Usage:
    pytest tests/test_health.py

Example:
    pytest tests/test_health.py -v

Dependencies:
    - tests.conftest: ``client`` fixture.

Notes:
    - This endpoint deliberately requires no authentication and touches
      no database, so it also serves as the fastest possible signal that
      the app process itself is healthy.

Author:
    TODO: Assign author name <author@example.com>
"""

from httpx import AsyncClient


async def test_health_check_returns_success_envelope(client: AsyncClient) -> None:
    """GET /health should return 200 with success=True and app metadata.

    Args:
        client (AsyncClient): The test HTTP client fixture.

    Returns:
        None.

    Raises:
        AssertionError: If the response status or body shape is wrong.
    """
    response = await client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert "app_name" in body["data"]
    assert "version" in body["data"]
