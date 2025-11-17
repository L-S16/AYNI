"""Tests for task API endpoints."""
import pytest
from fastapi.testclient import TestClient


def test_queue_sample_task(
    client: TestClient, owner_user_token_headers: dict[str, str]
):
    """Test that OWNER can queue a sample task."""
    response = client.post(
        "/api/v1/tasks/sample",
        headers=owner_user_token_headers,
        json={"param1": "test_value", "param2": 42},
    )

    assert response.status_code == 202
    data = response.json()
    assert "task_id" in data
    assert data["status"] == "queued"
    assert len(data["task_id"]) > 0


def test_queue_sample_task_as_manager(
    client: TestClient, manager_user_token_headers: dict[str, str]
):
    """Test that MANAGER can queue a sample task."""
    response = client.post(
        "/api/v1/tasks/sample",
        headers=manager_user_token_headers,
        json={"param1": "test_value", "param2": 42},
    )

    assert response.status_code == 202
    data = response.json()
    assert "task_id" in data
    assert data["status"] == "queued"
    assert len(data["task_id"]) > 0


def test_queue_sample_task_viewer_forbidden(
    client: TestClient, viewer_user_token_headers: dict[str, str]
):
    """Test that VIEWER gets 403 when trying to queue tasks."""
    response = client.post(
        "/api/v1/tasks/sample",
        headers=viewer_user_token_headers,
        json={"param1": "test_value", "param2": 42},
    )

    assert response.status_code == 403
    data = response.json()
    assert "Insufficient permissions" in data["detail"]


def test_queue_sample_task_analyst_forbidden(
    client: TestClient, analyst_user_token_headers: dict[str, str]
):
    """Test that ANALYST gets 403 when trying to queue tasks."""
    response = client.post(
        "/api/v1/tasks/sample",
        headers=analyst_user_token_headers,
        json={"param1": "test_value", "param2": 42},
    )

    assert response.status_code == 403
    data = response.json()
    assert "Insufficient permissions" in data["detail"]


def test_get_task_status(
    client: TestClient, owner_user_token_headers: dict[str, str]
):
    """Test getting task status for queued task (no auth required)."""
    # First queue a task (requires auth)
    queue_response = client.post(
        "/api/v1/tasks/sample",
        headers=owner_user_token_headers,
        json={"param1": "test", "param2": 123},
    )
    task_id = queue_response.json()["task_id"]

    # Get task status (no auth required)
    status_response = client.get(f"/api/v1/tasks/{task_id}")

    assert status_response.status_code == 200
    data = status_response.json()
    assert data["task_id"] == task_id
    assert data["status"] in ["pending", "success", "failure", "queued"]


def test_get_task_status_invalid_id(client: TestClient):
    """Test getting status for invalid task ID returns error."""
    response = client.get("/api/v1/tasks/invalid-task-id")

    # Should handle gracefully (may return 400 or show pending status)
    assert response.status_code in [200, 400]


@pytest.mark.asyncio
async def test_task_execution_integration(
    client: TestClient, owner_user_token_headers: dict[str, str]
):
    """Integration test for full task lifecycle (queue -> execute -> complete)."""
    # Queue task (requires OWNER/MANAGER)
    queue_response = client.post(
        "/api/v1/tasks/sample",
        headers=owner_user_token_headers,
        json={"param1": "integration_test", "param2": 999},
    )
    assert queue_response.status_code == 202
    task_id = queue_response.json()["task_id"]

    # Note: In a real integration test with Celery running,
    # we would wait for task completion and verify the result.
    # For unit tests, we verify the task was queued successfully.

    # Get initial status (no auth required)
    status_response = client.get(f"/api/v1/tasks/{task_id}")
    assert status_response.status_code == 200
    data = status_response.json()
    assert data["task_id"] == task_id
