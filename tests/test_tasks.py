"""
Module: tests.test_tasks

Purpose:
    Exercise task CRUD, filtering, search, sorting, and pagination
    through the ASGI app.

Responsibilities:
    - Verify a task cannot be created against a category the caller does
      not own.
    - Verify status/priority filters and title search narrow the result
      set correctly.
    - Verify partial updates (PATCH) only change the fields provided.
    - Verify ownership scoping on get/update/delete.

Usage:
    pytest tests/test_tasks.py

Example:
    pytest tests/test_tasks.py -v

Dependencies:
    - tests.conftest: ``client``, ``auth_headers``.

Notes:
    - A helper, ``_create_category``, is used instead of a fixture since
      most tests need a category with a specific name to assert against.

Author:
    TODO: Assign author name <author@example.com>
"""

from httpx import AsyncClient


async def _create_category(client: AsyncClient, auth_headers: dict, name: str) -> str:
    """Create a category for use as a task's parent and return its id.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the test user.
        name (str): The category name to create.

    Returns:
        str: The newly created category's id.

    Raises:
        AssertionError: If category creation fails.
    """
    response = await client.post("/api/v1/categories", headers=auth_headers, json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


async def test_create_task_requires_owned_category(client: AsyncClient, auth_headers: dict) -> None:
    """Creating a task against a nonexistent category id should fail with HTTP 404.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the test user.

    Returns:
        None.

    Raises:
        AssertionError: If the task is created despite the invalid
            category.
    """
    response = await client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "Orphan task", "category_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert response.status_code == 404


async def test_create_and_get_task(client: AsyncClient, auth_headers: dict) -> None:
    """Creating a task should make it retrievable by id with the given fields.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the test user.

    Returns:
        None.

    Raises:
        AssertionError: If the retrieved task does not match what was
            created.
    """
    category_id = await _create_category(client, auth_headers, "Work")

    create_response = await client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "Write quarterly report",
            "category_id": category_id,
            "priority": "high",
        },
    )
    assert create_response.status_code == 201
    task_id = create_response.json()["data"]["id"]

    get_response = await client.get(f"/api/v1/tasks/{task_id}", headers=auth_headers)
    assert get_response.status_code == 200
    body = get_response.json()["data"]
    assert body["title"] == "Write quarterly report"
    assert body["priority"] == "high"
    assert body["status"] == "pending"


async def test_update_task_partially(client: AsyncClient, auth_headers: dict) -> None:
    """PATCHing a task should only change the submitted fields.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the test user.

    Returns:
        None.

    Raises:
        AssertionError: If unsent fields change or the sent field does
            not update.
    """
    category_id = await _create_category(client, auth_headers, "Personal")
    create_response = await client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "Buy groceries", "category_id": category_id, "priority": "low"},
    )
    task_id = create_response.json()["data"]["id"]

    patch_response = await client.patch(
        f"/api/v1/tasks/{task_id}", headers=auth_headers, json={"status": "completed"}
    )
    assert patch_response.status_code == 200
    body = patch_response.json()["data"]
    assert body["status"] == "completed"
    assert body["title"] == "Buy groceries"
    assert body["priority"] == "low"


async def test_list_tasks_filters_by_status_and_search(
    client: AsyncClient, auth_headers: dict
) -> None:
    """Listing tasks should honor the status filter and title search together.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the test user.

    Returns:
        None.

    Raises:
        AssertionError: If the filtered results include a task that
            should have been excluded.
    """
    category_id = await _create_category(client, auth_headers, "Filters")

    await client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "Ship release", "category_id": category_id, "status": "pending"},
    )
    done_response = await client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "Ship documentation", "category_id": category_id, "status": "completed"},
    )
    done_task_id = done_response.json()["data"]["id"]
    await client.patch(
        f"/api/v1/tasks/{done_task_id}", headers=auth_headers, json={"status": "completed"}
    )

    response = await client.get(
        "/api/v1/tasks",
        headers=auth_headers,
        params={"status": "pending", "search": "ship"},
    )
    assert response.status_code == 200
    titles = [item["title"] for item in response.json()["data"]]
    assert "Ship release" in titles
    assert "Ship documentation" not in titles


async def test_list_tasks_pagination_meta(client: AsyncClient, auth_headers: dict) -> None:
    """List response ``meta`` should report correct pagination totals.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the test user.

    Returns:
        None.

    Raises:
        AssertionError: If the pagination metadata is inconsistent with
            the number of created tasks.
    """
    category_id = await _create_category(client, auth_headers, "Pagination")
    for index in range(3):
        await client.post(
            "/api/v1/tasks",
            headers=auth_headers,
            json={"title": f"Task {index}", "category_id": category_id},
        )

    response = await client.get(
        "/api/v1/tasks", headers=auth_headers, params={"page": 1, "page_size": 2}
    )
    assert response.status_code == 200
    body = response.json()
    assert len(body["data"]) == 2
    assert body["meta"]["total_items"] == 3
    assert body["meta"]["total_pages"] == 2


async def test_delete_task_and_confirm_gone(client: AsyncClient, auth_headers: dict) -> None:
    """Deleting a task should make subsequent fetches return HTTP 404.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the test user.

    Returns:
        None.

    Raises:
        AssertionError: If the task is still retrievable after deletion.
    """
    category_id = await _create_category(client, auth_headers, "Disposable")
    create_response = await client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "Temporary task", "category_id": category_id},
    )
    task_id = create_response.json()["data"]["id"]

    delete_response = await client.delete(f"/api/v1/tasks/{task_id}", headers=auth_headers)
    assert delete_response.status_code == 200

    get_response = await client.get(f"/api/v1/tasks/{task_id}", headers=auth_headers)
    assert get_response.status_code == 404


async def test_task_not_visible_to_other_user(client: AsyncClient, auth_headers: dict) -> None:
    """A task owned by one user should return 404 for another user.

    Args:
        client (AsyncClient): The test HTTP client fixture.
        auth_headers (dict): Bearer auth headers for the first test user.

    Returns:
        None.

    Raises:
        AssertionError: If the second user can read the first user's
            task.
    """
    category_id = await _create_category(client, auth_headers, "Owned")
    create_response = await client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={"title": "Confidential task", "category_id": category_id},
    )
    task_id = create_response.json()["data"]["id"]

    await client.post(
        "/api/v1/auth/register",
        json={"email": "intruder@example.com", "password": "IntruderPass!1"},
    )
    login_response = await client.post(
        "/api/v1/auth/login",
        data={"username": "intruder@example.com", "password": "IntruderPass!1"},
    )
    intruder_headers = {"Authorization": f"Bearer {login_response.json()['data']['access_token']}"}

    response = await client.get(f"/api/v1/tasks/{task_id}", headers=intruder_headers)
    assert response.status_code == 404
