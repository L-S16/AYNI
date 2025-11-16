"""
Role-Based Access Control (RBAC) tests for monitoring endpoints.

Tests verify proper RBAC enforcement for:
- GET /api/v1/monitoring/metrics - OWNER, MANAGER
- GET /api/v1/monitoring/celery/tasks - OWNER only
- GET /api/v1/monitoring/celery/task/{task_id} - OWNER only
- GET /api/v1/monitoring/test-error - OWNER only
"""

from fastapi.testclient import TestClient

from app.core.config import settings


class TestMonitoringMetricsEndpoint:
    """Test GET /api/v1/monitoring/metrics - requires OWNER or MANAGER role"""

    def test_owner_can_access_metrics(
        self, client: TestClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER role should successfully access metrics"""
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/metrics",
            headers=owner_user_token_headers,
        )
        assert response.status_code == 200

    def test_manager_can_access_metrics(
        self, client: TestClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER role should successfully access metrics"""
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/metrics",
            headers=manager_user_token_headers,
        )
        assert response.status_code == 200

    def test_analyst_cannot_access_metrics(
        self, client: TestClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST role should get 403 Forbidden"""
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/metrics",
            headers=analyst_user_token_headers,
        )
        assert response.status_code == 403

    def test_viewer_cannot_access_metrics(
        self, client: TestClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER role should get 403 Forbidden"""
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/metrics",
            headers=viewer_user_token_headers,
        )
        assert response.status_code == 403

    def test_unauthenticated_cannot_access_metrics(self, client: TestClient) -> None:
        """Unauthenticated request should get 401 Unauthorized"""
        response = client.get(f"{settings.API_V1_STR}/monitoring/metrics")
        assert response.status_code == 401


class TestCeleryTasksEndpoint:
    """Test GET /api/v1/monitoring/celery/tasks - requires OWNER role only"""

    def test_owner_can_list_celery_tasks(
        self, client: TestClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER role should successfully list Celery tasks"""
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/celery/tasks",
            headers=owner_user_token_headers,
        )
        assert response.status_code == 200

    def test_manager_cannot_list_celery_tasks(
        self, client: TestClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER role should get 403 Forbidden"""
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/celery/tasks",
            headers=manager_user_token_headers,
        )
        assert response.status_code == 403

    def test_analyst_cannot_list_celery_tasks(
        self, client: TestClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST role should get 403 Forbidden"""
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/celery/tasks",
            headers=analyst_user_token_headers,
        )
        assert response.status_code == 403

    def test_viewer_cannot_list_celery_tasks(
        self, client: TestClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER role should get 403 Forbidden"""
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/celery/tasks",
            headers=viewer_user_token_headers,
        )
        assert response.status_code == 403

    def test_unauthenticated_cannot_list_celery_tasks(self, client: TestClient) -> None:
        """Unauthenticated request should get 401 Unauthorized"""
        response = client.get(f"{settings.API_V1_STR}/monitoring/celery/tasks")
        assert response.status_code == 401


class TestCeleryTaskByIdEndpoint:
    """Test GET /api/v1/monitoring/celery/task/{task_id} - requires OWNER role only"""

    def test_owner_can_get_celery_task(
        self, client: TestClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER role should access Celery task by ID (may get 404 if task doesn't exist)"""
        fake_task_id = "12345678-1234-1234-1234-123456789abc"
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/celery/task/{fake_task_id}",
            headers=owner_user_token_headers,
        )
        # Should not get 401 or 403 (may get 404 if task doesn't exist, or 500 if celery not running)
        assert response.status_code not in [401, 403]

    def test_manager_cannot_get_celery_task(
        self, client: TestClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER role should get 403 Forbidden"""
        fake_task_id = "12345678-1234-1234-1234-123456789abc"
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/celery/task/{fake_task_id}",
            headers=manager_user_token_headers,
        )
        assert response.status_code == 403

    def test_analyst_cannot_get_celery_task(
        self, client: TestClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST role should get 403 Forbidden"""
        fake_task_id = "12345678-1234-1234-1234-123456789abc"
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/celery/task/{fake_task_id}",
            headers=analyst_user_token_headers,
        )
        assert response.status_code == 403

    def test_unauthenticated_cannot_get_celery_task(self, client: TestClient) -> None:
        """Unauthenticated request should get 401 Unauthorized"""
        fake_task_id = "12345678-1234-1234-1234-123456789abc"
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/celery/task/{fake_task_id}"
        )
        assert response.status_code == 401


class TestMonitoringTestErrorEndpoint:
    """Test GET /api/v1/monitoring/test-error - requires OWNER role only"""

    def test_owner_can_trigger_test_error(
        self, client: TestClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER role should successfully trigger test error (expect 500)"""
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/test-error",
            headers=owner_user_token_headers,
        )
        # Endpoint intentionally raises error, so expect 500 (not 401/403)
        assert response.status_code == 500

    def test_manager_cannot_trigger_test_error(
        self, client: TestClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER role should get 403 Forbidden"""
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/test-error",
            headers=manager_user_token_headers,
        )
        assert response.status_code == 403

    def test_analyst_cannot_trigger_test_error(
        self, client: TestClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST role should get 403 Forbidden"""
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/test-error",
            headers=analyst_user_token_headers,
        )
        assert response.status_code == 403

    def test_viewer_cannot_trigger_test_error(
        self, client: TestClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER role should get 403 Forbidden"""
        response = client.get(
            f"{settings.API_V1_STR}/monitoring/test-error",
            headers=viewer_user_token_headers,
        )
        assert response.status_code == 403

    def test_unauthenticated_cannot_trigger_test_error(
        self, client: TestClient
    ) -> None:
        """Unauthenticated request should get 401 Unauthorized"""
        response = client.get(f"{settings.API_V1_STR}/monitoring/test-error")
        assert response.status_code == 401
