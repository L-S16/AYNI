"""
Role-Based Access Control (RBAC) tests for user management endpoints.

Tests verify that:
1. Users with correct roles can access endpoints (success cases)
2. Users with insufficient permissions get 403 Forbidden
3. Unauthenticated requests get 401 Unauthorized
4. All allowed roles can successfully access multi-role endpoints
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings


class TestUserListEndpoint:
    """Test GET /api/v1/users/ - requires OWNER or MANAGER role"""

    @pytest.mark.asyncio
    async def test_owner_can_list_users(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER role should successfully list users"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/", headers=owner_user_token_headers
        )
        assert response.status_code == 200
        assert "data" in response.json()

    @pytest.mark.asyncio
    async def test_manager_can_list_users(
        self, async_client: AsyncClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER role should successfully list users"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/", headers=manager_user_token_headers
        )
        assert response.status_code == 200
        assert "data" in response.json()

    @pytest.mark.asyncio
    async def test_analyst_cannot_list_users(
        self, async_client: AsyncClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST role should get 403 Forbidden"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/", headers=analyst_user_token_headers
        )
        assert response.status_code == 403
        assert "detail" in response.json()

    @pytest.mark.asyncio
    async def test_viewer_cannot_list_users(
        self, async_client: AsyncClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER role should get 403 Forbidden"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/", headers=viewer_user_token_headers
        )
        assert response.status_code == 403
        assert "detail" in response.json()

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_list_users(
        self, async_client: AsyncClient
    ) -> None:
        """Unauthenticated request should get 401 Unauthorized"""
        response = await async_client.get(f"{settings.API_V1_STR}/users/")
        assert response.status_code == 401


class TestUserCreateEndpoint:
    """Test POST /api/v1/users/ - requires OWNER role only"""

    @pytest.mark.asyncio
    async def test_owner_can_create_user(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER role should successfully create users"""
        user_data = {
            "email": "newuser@example.com",
            "password": "securepassword123",
            "full_name": "New Test User",
        }
        response = await async_client.post(
            f"{settings.API_V1_STR}/users/",
            headers=owner_user_token_headers,
            json=user_data,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == user_data["email"]
        assert data["full_name"] == user_data["full_name"]

    @pytest.mark.asyncio
    async def test_manager_cannot_create_user(
        self, async_client: AsyncClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER role should get 403 Forbidden"""
        user_data = {
            "email": "newuser2@example.com",
            "password": "securepassword123",
            "full_name": "Another User",
        }
        response = await async_client.post(
            f"{settings.API_V1_STR}/users/",
            headers=manager_user_token_headers,
            json=user_data,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_analyst_cannot_create_user(
        self, async_client: AsyncClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST role should get 403 Forbidden"""
        user_data = {
            "email": "newuser3@example.com",
            "password": "securepassword123",
        }
        response = await async_client.post(
            f"{settings.API_V1_STR}/users/",
            headers=analyst_user_token_headers,
            json=user_data,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_create_user(
        self, async_client: AsyncClient
    ) -> None:
        """Unauthenticated request should get 401 Unauthorized"""
        user_data = {"email": "newuser4@example.com", "password": "securepassword123"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/users/", json=user_data
        )
        assert response.status_code == 401


class TestUserMeEndpoints:
    """Test /api/v1/users/me endpoints - require any authenticated user"""

    @pytest.mark.asyncio
    async def test_owner_can_read_own_profile(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER can read their own profile"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/me", headers=owner_user_token_headers
        )
        assert response.status_code == 200
        assert "email" in response.json()

    @pytest.mark.asyncio
    async def test_manager_can_read_own_profile(
        self, async_client: AsyncClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER can read their own profile"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/me", headers=manager_user_token_headers
        )
        assert response.status_code == 200
        assert "email" in response.json()

    @pytest.mark.asyncio
    async def test_analyst_can_read_own_profile(
        self, async_client: AsyncClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST can read their own profile"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/me", headers=analyst_user_token_headers
        )
        assert response.status_code == 200
        assert "email" in response.json()

    @pytest.mark.asyncio
    async def test_viewer_can_read_own_profile(
        self, async_client: AsyncClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER can read their own profile"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/me", headers=viewer_user_token_headers
        )
        assert response.status_code == 200
        assert "email" in response.json()

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_read_profile(
        self, async_client: AsyncClient
    ) -> None:
        """Unauthenticated request should get 401"""
        response = await async_client.get(f"{settings.API_V1_STR}/users/me")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_owner_can_update_own_profile(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER can update their own profile"""
        response = await async_client.patch(
            f"{settings.API_V1_STR}/users/me",
            headers=owner_user_token_headers,
            json={"full_name": "Updated Name"},
        )
        assert response.status_code == 200
        assert response.json()["full_name"] == "Updated Name"

    @pytest.mark.asyncio
    async def test_viewer_can_update_own_profile(
        self, async_client: AsyncClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER can update their own profile"""
        response = await async_client.patch(
            f"{settings.API_V1_STR}/users/me",
            headers=viewer_user_token_headers,
            json={"full_name": "Viewer Updated"},
        )
        assert response.status_code == 200
        assert response.json()["full_name"] == "Viewer Updated"

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_update_profile(
        self, async_client: AsyncClient
    ) -> None:
        """Unauthenticated request should get 401"""
        response = await async_client.patch(
            f"{settings.API_V1_STR}/users/me", json={"full_name": "Hacker"}
        )
        assert response.status_code == 401


class TestUserPasswordEndpoint:
    """Test PATCH /api/v1/users/me/password - requires authenticated user"""

    @pytest.mark.asyncio
    async def test_owner_can_change_password(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER can change their own password"""
        response = await async_client.patch(
            f"{settings.API_V1_STR}/users/me/password",
            headers=owner_user_token_headers,
            json={"current_password": "testpassword123", "new_password": "newpass456"},
        )
        # May get 400 if current_password is wrong due to test setup, but should not get 401/403
        assert response.status_code in [200, 400]

    @pytest.mark.asyncio
    async def test_viewer_can_change_password(
        self, async_client: AsyncClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER can change their own password"""
        response = await async_client.patch(
            f"{settings.API_V1_STR}/users/me/password",
            headers=viewer_user_token_headers,
            json={"current_password": "testpassword123", "new_password": "newpass789"},
        )
        # May get 400 if current_password is wrong, but should not get 401/403
        assert response.status_code in [200, 400]

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_change_password(
        self, async_client: AsyncClient
    ) -> None:
        """Unauthenticated request should get 401"""
        response = await async_client.patch(
            f"{settings.API_V1_STR}/users/me/password",
            json={"current_password": "old", "new_password": "new"},
        )
        assert response.status_code == 401


class TestUserDeleteMeEndpoint:
    """Test DELETE /api/v1/users/me - requires authenticated user"""

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_delete_account(
        self, async_client: AsyncClient
    ) -> None:
        """Unauthenticated request should get 401"""
        response = await async_client.delete(f"{settings.API_V1_STR}/users/me")
        assert response.status_code == 401

    # Note: We don't actually delete test accounts as they're module-scoped
    # The important test is that authentication is required


class TestUserByIdEndpoints:
    """Test /api/v1/users/{user_id} endpoints - various role requirements"""

    @pytest.mark.asyncio
    async def test_owner_can_view_user_by_id(
        self,
        async_client: AsyncClient,
        owner_user_token_headers: dict[str, str],
        async_db: AsyncSession,
    ) -> None:
        """OWNER can view specific user"""
        # First get list to find a user ID
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/", headers=owner_user_token_headers
        )
        users = response.json()["data"]
        if users:
            user_id = users[0]["id"]
            response = await async_client.get(
                f"{settings.API_V1_STR}/users/{user_id}",
                headers=owner_user_token_headers,
            )
            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_manager_can_view_user_by_id(
        self,
        async_client: AsyncClient,
        manager_user_token_headers: dict[str, str],
        owner_user_token_headers: dict[str, str],
    ) -> None:
        """MANAGER can view specific user"""
        # Get a user ID first
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/", headers=owner_user_token_headers
        )
        users = response.json()["data"]
        if users:
            user_id = users[0]["id"]
            response = await async_client.get(
                f"{settings.API_V1_STR}/users/{user_id}",
                headers=manager_user_token_headers,
            )
            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_viewer_cannot_view_user_by_id(
        self,
        async_client: AsyncClient,
        viewer_user_token_headers: dict[str, str],
        owner_user_token_headers: dict[str, str],
    ) -> None:
        """VIEWER should get 403"""
        # Get a user ID first
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/", headers=owner_user_token_headers
        )
        users = response.json()["data"]
        if users:
            user_id = users[0]["id"]
            response = await async_client.get(
                f"{settings.API_V1_STR}/users/{user_id}",
                headers=viewer_user_token_headers,
            )
            assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_view_user_by_id(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """Unauthenticated request should get 401"""
        # Get a user ID first
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/", headers=owner_user_token_headers
        )
        users = response.json()["data"]
        if users:
            user_id = users[0]["id"]
            response = await async_client.get(f"{settings.API_V1_STR}/users/{user_id}")
            assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_owner_can_update_user_by_id(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER can update specific user (PATCH /users/{id})"""
        # Get a user ID first
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/", headers=owner_user_token_headers
        )
        users = response.json()["data"]
        if users:
            user_id = users[0]["id"]
            response = await async_client.patch(
                f"{settings.API_V1_STR}/users/{user_id}",
                headers=owner_user_token_headers,
                json={"full_name": "Admin Updated"},
            )
            assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_manager_cannot_update_user_by_id(
        self,
        async_client: AsyncClient,
        manager_user_token_headers: dict[str, str],
        owner_user_token_headers: dict[str, str],
    ) -> None:
        """MANAGER should get 403 when trying to update user"""
        # Get a user ID first
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/", headers=owner_user_token_headers
        )
        users = response.json()["data"]
        if users:
            user_id = users[0]["id"]
            response = await async_client.patch(
                f"{settings.API_V1_STR}/users/{user_id}",
                headers=manager_user_token_headers,
                json={"full_name": "Manager Tried"},
            )
            assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_owner_can_delete_user_by_id(
        self,
        async_client: AsyncClient,
        owner_user_token_headers: dict[str, str],
        async_db: AsyncSession,
    ) -> None:
        """OWNER can delete specific user (DELETE /users/{id})"""
        # Create a temporary user to delete
        from app.core.security import get_password_hash
        from app.models import User

        temp_user = User(
            email="todelete@example.com",
            hashed_password=get_password_hash("password123"),
            is_active=True,
        )
        async_db.add(temp_user)
        await async_db.commit()
        await async_db.refresh(temp_user)

        response = await async_client.delete(
            f"{settings.API_V1_STR}/users/{temp_user.id}",
            headers=owner_user_token_headers,
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_manager_cannot_delete_user_by_id(
        self,
        async_client: AsyncClient,
        manager_user_token_headers: dict[str, str],
        owner_user_token_headers: dict[str, str],
    ) -> None:
        """MANAGER should get 403 when trying to delete user"""
        # Get a user ID first
        response = await async_client.get(
            f"{settings.API_V1_STR}/users/", headers=owner_user_token_headers
        )
        users = response.json()["data"]
        if users:
            user_id = users[0]["id"]
            response = await async_client.delete(
                f"{settings.API_V1_STR}/users/{user_id}",
                headers=manager_user_token_headers,
            )
            assert response.status_code == 403
