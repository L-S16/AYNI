"""
Role-Based Access Control (RBAC) tests for admin/utility endpoints.

Tests verify proper RBAC enforcement for:
- POST /api/v1/utils/test-email/ - OWNER only
- POST /api/v1/tasks/sample - OWNER, MANAGER
- POST /api/v1/private/users/ - OWNER only
"""

import pytest
from httpx import AsyncClient

from app.core.config import settings


class TestUtilsTestEmailEndpoint:
    """Test POST /api/v1/utils/test-email/ - requires OWNER role only"""

    @pytest.mark.asyncio
    async def test_owner_can_send_test_email(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER role should successfully send test email"""
        email_data = {"email_to": "test@example.com"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/utils/test-email/",
            headers=owner_user_token_headers,
            json=email_data,
        )
        assert response.status_code == 201

    @pytest.mark.asyncio
    async def test_manager_cannot_send_test_email(
        self, async_client: AsyncClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER role should get 403 Forbidden"""
        email_data = {"email_to": "test@example.com"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/utils/test-email/",
            headers=manager_user_token_headers,
            json=email_data,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_analyst_cannot_send_test_email(
        self, async_client: AsyncClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST role should get 403 Forbidden"""
        email_data = {"email_to": "test@example.com"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/utils/test-email/",
            headers=analyst_user_token_headers,
            json=email_data,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_viewer_cannot_send_test_email(
        self, async_client: AsyncClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER role should get 403 Forbidden"""
        email_data = {"email_to": "test@example.com"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/utils/test-email/",
            headers=viewer_user_token_headers,
            json=email_data,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_send_test_email(
        self, async_client: AsyncClient
    ) -> None:
        """Unauthenticated request should get 401 Unauthorized"""
        email_data = {"email_to": "test@example.com"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/utils/test-email/", json=email_data
        )
        assert response.status_code == 401


class TestTasksSampleEndpoint:
    """Test POST /api/v1/tasks/sample - requires OWNER or MANAGER role"""

    @pytest.mark.asyncio
    async def test_owner_can_queue_task(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER role should successfully queue sample task"""
        response = await async_client.post(
            f"{settings.API_V1_STR}/tasks/sample", headers=owner_user_token_headers
        )
        # Should not get 401 or 403 (may get 200 or 500 depending on Celery availability)
        assert response.status_code not in [401, 403]

    @pytest.mark.asyncio
    async def test_manager_can_queue_task(
        self, async_client: AsyncClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER role should successfully queue sample task"""
        response = await async_client.post(
            f"{settings.API_V1_STR}/tasks/sample", headers=manager_user_token_headers
        )
        # Should not get 401 or 403 (may get 200 or 500 depending on Celery availability)
        assert response.status_code not in [401, 403]

    @pytest.mark.asyncio
    async def test_analyst_cannot_queue_task(
        self, async_client: AsyncClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST role should get 403 Forbidden"""
        response = await async_client.post(
            f"{settings.API_V1_STR}/tasks/sample", headers=analyst_user_token_headers
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_viewer_cannot_queue_task(
        self, async_client: AsyncClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER role should get 403 Forbidden"""
        response = await async_client.post(
            f"{settings.API_V1_STR}/tasks/sample", headers=viewer_user_token_headers
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_queue_task(
        self, async_client: AsyncClient
    ) -> None:
        """Unauthenticated request should get 401 Unauthorized"""
        response = await async_client.post(f"{settings.API_V1_STR}/tasks/sample")
        assert response.status_code == 401


class TestPrivateUserCreateEndpoint:
    """Test POST /api/v1/private/users/ - requires OWNER role only"""

    @pytest.mark.asyncio
    async def test_owner_can_create_private_user(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER role should successfully create user via private endpoint"""
        user_data = {
            "email": "private_user@example.com",
            "password": "securepass123",
            "full_name": "Private User",
            "is_verified": True,
        }
        response = await async_client.post(
            f"{settings.API_V1_STR}/private/users/",
            headers=owner_user_token_headers,
            json=user_data,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == user_data["email"]
        assert data["is_verified"] == user_data["is_verified"]

    @pytest.mark.asyncio
    async def test_manager_cannot_create_private_user(
        self, async_client: AsyncClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER role should get 403 Forbidden"""
        user_data = {
            "email": "private_manager@example.com",
            "password": "securepass123",
            "full_name": "Manager User",
        }
        response = await async_client.post(
            f"{settings.API_V1_STR}/private/users/",
            headers=manager_user_token_headers,
            json=user_data,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_analyst_cannot_create_private_user(
        self, async_client: AsyncClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST role should get 403 Forbidden"""
        user_data = {
            "email": "private_analyst@example.com",
            "password": "securepass123",
            "full_name": "Analyst User",
        }
        response = await async_client.post(
            f"{settings.API_V1_STR}/private/users/",
            headers=analyst_user_token_headers,
            json=user_data,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_viewer_cannot_create_private_user(
        self, async_client: AsyncClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER role should get 403 Forbidden"""
        user_data = {
            "email": "private_viewer@example.com",
            "password": "securepass123",
            "full_name": "Viewer User",
        }
        response = await async_client.post(
            f"{settings.API_V1_STR}/private/users/",
            headers=viewer_user_token_headers,
            json=user_data,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_create_private_user(
        self, async_client: AsyncClient
    ) -> None:
        """Unauthenticated request should get 401 Unauthorized"""
        user_data = {
            "email": "private_hacker@example.com",
            "password": "securepass123",
            "full_name": "Hacker",
        }
        response = await async_client.post(
            f"{settings.API_V1_STR}/private/users/", json=user_data
        )
        assert response.status_code == 401
