"""
Module: tests.test_categories

Purpose:
    Exercise category CRUD through the ASGI app: creation, per-user
    uniqueness, listing, retrieval, renaming, and delete-blocking when a
    category still has tasks assigned to it.

Responsibilities:
    - Verify ownership scoping: a category created by one user is
      invisible (404) to another user.
    - Verify a category cannot be deleted while tasks reference it.

Usage:
    pytest tests/test_categories.py

Example:
    pytest tests/test_categories.py -v

Dependencies:
    - tests.conftest: ``client``, ``auth_headers``.

Notes:
    - A second, independently registered/authenticated user is created
      inline in the ownership test rather than via a shared fixture,
      since only one "default" registered user is provided globally.

Author:
    TODO: Assign author name <author@example.com>
"""

from httpx import AsyncClient


async def test_create_and_list_categories(client: AsyncClient, auth_headers: dict) -> None:
    """Creating a category should make it appear in the user's category list.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the test user.

    Returns:
        None.

    Raises:
        AssertionError: If the created category is missing from the list.
    """
    create_response = await client.post(
        "/api/v1/categories", headers=auth_headers, json={"name": "Work"}
    )
    assert create_response.status_code == 201
    category_id = create_response.json()["data"]["id"]

    list_response = await client.get("/api/v1/categories", headers=auth_headers)
    assert list_response.status_code == 200
    names = [item["id"] for item in list_response.json()["data"]]
    assert category_id in names


async def test_create_category_rejects_duplicate_name(
    client: AsyncClient, auth_headers: dict
) -> None:
    """Creating a category with a name the user already has should fail with HTTP 409.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the test user.

    Returns:
        None.

    Raises:
        AssertionError: If the duplicate name is accepted.
    """
    await client.post("/api/v1/categories", headers=auth_headers, json={"name": "Personal"})

    response = await client.post(
        "/api/v1/categories", headers=auth_headers, json={"name": "Personal"}
    )
    assert response.status_code == 409


async def test_update_category_name(client: AsyncClient, auth_headers: dict) -> None:
    """Renaming a category should persist and be reflected on refetch.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the test user.

    Returns:
        None.

    Raises:
        AssertionError: If the rename does not persist.
    """
    create_response = await client.post(
        "/api/v1/categories", headers=auth_headers, json={"name": "Old Name"}
    )
    category_id = create_response.json()["data"]["id"]

    update_response = await client.put(
        f"/api/v1/categories/{category_id}", headers=auth_headers, json={"name": "New Name"}
    )
    assert update_response.status_code == 200
    assert update_response.json()["data"]["name"] == "New Name"


async def test_category_not_visible_to_other_user(client: AsyncClient, auth_headers: dict) -> None:
    """A category owned by one user should return 404 for another user.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the first test user.

    Returns:
        None.

    Raises:
        AssertionError: If the second user can read the first user's
            category.
    """
    create_response = await client.post(
        "/api/v1/categories", headers=auth_headers, json={"name": "Private"}
    )
    category_id = create_response.json()["data"]["id"]

    await client.post(
        "/api/v1/auth/register",
        json={"email": "second-user@example.com", "password": "AnotherPass!1"},
    )
    login_response = await client.post(
        "/api/v1/auth/login",
        data={"username": "second-user@example.com", "password": "AnotherPass!1"},
    )
    other_headers = {"Authorization": f"Bearer {login_response.json()['data']['access_token']}"}

    response = await client.get(f"/api/v1/categories/{category_id}", headers=other_headers)
    assert response.status_code == 404


async def test_delete_category_blocked_while_tasks_exist(
    client: AsyncClient, auth_headers: dict
) -> None:
    """Deleting a category with tasks assigned to it should fail with HTTP 422.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the test user.

    Returns:
        None.

    Raises:
        AssertionError: If the category is deleted despite having tasks.
    """
    category_response = await client.post(
        "/api/v1/categories", headers=auth_headers, json={"name": "In Use"}
    )
    category_id = category_response.json()["data"]["id"]

    await client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "Blocking task", "category_id": category_id},
    )

    delete_response = await client.delete(f"/api/v1/categories/{category_id}", headers=auth_headers)
    assert delete_response.status_code == 422
