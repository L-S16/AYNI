"""
Role-Based Access Control (RBAC) tests for item endpoints.

Tests verify proper RBAC enforcement for:
- GET /api/v1/items/ - All roles (VIEWER+)
- GET /api/v1/items/{id} - All roles (VIEWER+)
- POST /api/v1/items/ - OWNER, MANAGER only
- PUT /api/v1/items/{id} - OWNER, MANAGER only
- DELETE /api/v1/items/{id} - OWNER, MANAGER only
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient

from app.core.config import settings


class TestItemListEndpoint:
    """Test GET /api/v1/items/ - requires VIEWER, ANALYST, MANAGER, or OWNER role"""

    @pytest.mark.asyncio
    async def test_owner_can_list_items(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER role should successfully list items"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/items/", headers=owner_user_token_headers
        )
        assert response.status_code == 200
        assert "data" in response.json()

    @pytest.mark.asyncio
    async def test_manager_can_list_items(
        self, async_client: AsyncClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER role should successfully list items"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/items/", headers=manager_user_token_headers
        )
        assert response.status_code == 200
        assert "data" in response.json()

    @pytest.mark.asyncio
    async def test_analyst_can_list_items(
        self, async_client: AsyncClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST role should successfully list items"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/items/", headers=analyst_user_token_headers
        )
        assert response.status_code == 200
        assert "data" in response.json()

    @pytest.mark.asyncio
    async def test_viewer_can_list_items(
        self, async_client: AsyncClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER role should successfully list items"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/items/", headers=viewer_user_token_headers
        )
        assert response.status_code == 200
        assert "data" in response.json()

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_list_items(
        self, async_client: AsyncClient
    ) -> None:
        """Unauthenticated request should get 401 Unauthorized"""
        response = await async_client.get(f"{settings.API_V1_STR}/items/")
        assert response.status_code == 401


class TestItemCreateEndpoint:
    """Test POST /api/v1/items/ - requires OWNER or MANAGER role"""

    @pytest.mark.asyncio
    async def test_owner_can_create_item(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER role should successfully create items"""
        item_data = {"title": "Owner Item", "description": "Created by owner"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/items/",
            headers=owner_user_token_headers,
            json=item_data,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == item_data["title"]
        assert data["description"] == item_data["description"]

    @pytest.mark.asyncio
    async def test_manager_can_create_item(
        self, async_client: AsyncClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER role should successfully create items"""
        item_data = {"title": "Manager Item", "description": "Created by manager"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/items/",
            headers=manager_user_token_headers,
            json=item_data,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == item_data["title"]

    @pytest.mark.asyncio
    async def test_analyst_cannot_create_item(
        self, async_client: AsyncClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST role should get 403 Forbidden"""
        item_data = {"title": "Analyst Item", "description": "Should fail"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/items/",
            headers=analyst_user_token_headers,
            json=item_data,
        )
        assert response.status_code == 403
        assert "detail" in response.json()

    @pytest.mark.asyncio
    async def test_viewer_cannot_create_item(
        self, async_client: AsyncClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER role should get 403 Forbidden"""
        item_data = {"title": "Viewer Item", "description": "Should fail"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/items/",
            headers=viewer_user_token_headers,
            json=item_data,
        )
        assert response.status_code == 403
        assert "detail" in response.json()

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_create_item(
        self, async_client: AsyncClient
    ) -> None:
        """Unauthenticated request should get 401 Unauthorized"""
        item_data = {"title": "Hacker Item", "description": "Should fail"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/items/", json=item_data
        )
        assert response.status_code == 401


class TestItemGetByIdEndpoint:
    """Test GET /api/v1/items/{id} - requires VIEWER, ANALYST, MANAGER, or OWNER role"""

    @pytest_asyncio.fixture
    async def sample_item_id(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> str:
        """Create a sample item and return its ID (async)"""
        item_data = {"title": "Test Item", "description": "For GET tests"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/items/",
            headers=owner_user_token_headers,
            json=item_data,
        )
        return response.json()["id"]

    @pytest.mark.asyncio
    async def test_owner_can_get_item(
        self,
        async_client: AsyncClient,
        owner_user_token_headers: dict[str, str],
        sample_item_id: str,
    ) -> None:
        """OWNER can read item by ID"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/items/{sample_item_id}",
            headers=owner_user_token_headers,
        )
        assert response.status_code == 200
        assert response.json()["id"] == sample_item_id

    @pytest.mark.asyncio
    async def test_manager_can_get_item(
        self,
        async_client: AsyncClient,
        manager_user_token_headers: dict[str, str],
        sample_item_id: str,
    ) -> None:
        """MANAGER can read item by ID"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/items/{sample_item_id}",
            headers=manager_user_token_headers,
        )
        assert response.status_code == 200
        assert response.json()["id"] == sample_item_id

    @pytest.mark.asyncio
    async def test_analyst_can_get_item(
        self,
        async_client: AsyncClient,
        analyst_user_token_headers: dict[str, str],
        sample_item_id: str,
    ) -> None:
        """ANALYST can read item by ID"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/items/{sample_item_id}",
            headers=analyst_user_token_headers,
        )
        assert response.status_code == 200
        assert response.json()["id"] == sample_item_id

    @pytest.mark.asyncio
    async def test_viewer_can_get_item(
        self,
        async_client: AsyncClient,
        viewer_user_token_headers: dict[str, str],
        sample_item_id: str,
    ) -> None:
        """VIEWER can read item by ID"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/items/{sample_item_id}",
            headers=viewer_user_token_headers,
        )
        assert response.status_code == 200
        assert response.json()["id"] == sample_item_id

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_get_item(
        self, async_client: AsyncClient, sample_item_id: str
    ) -> None:
        """Unauthenticated request should get 401"""
        response = await async_client.get(
            f"{settings.API_V1_STR}/items/{sample_item_id}"
        )
        assert response.status_code == 401


class TestItemUpdateEndpoint:
    """Test PUT /api/v1/items/{id} - requires OWNER or MANAGER role"""

    @pytest_asyncio.fixture
    async def sample_item_id(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> str:
        """Create a sample item and return its ID (async)"""
        item_data = {"title": "Update Test Item", "description": "Will be updated"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/items/",
            headers=owner_user_token_headers,
            json=item_data,
        )
        return response.json()["id"]

    @pytest.mark.asyncio
    async def test_owner_can_update_item(
        self,
        async_client: AsyncClient,
        owner_user_token_headers: dict[str, str],
        sample_item_id: str,
    ) -> None:
        """OWNER can update item"""
        update_data = {"title": "Updated by Owner", "description": "Owner modified"}
        response = await async_client.put(
            f"{settings.API_V1_STR}/items/{sample_item_id}",
            headers=owner_user_token_headers,
            json=update_data,
        )
        assert response.status_code == 200
        assert response.json()["title"] == update_data["title"]

    @pytest.mark.asyncio
    async def test_manager_can_update_item(
        self,
        async_client: AsyncClient,
        manager_user_token_headers: dict[str, str],
        sample_item_id: str,
    ) -> None:
        """MANAGER can update item"""
        update_data = {
            "title": "Updated by Manager",
            "description": "Manager modified",
        }
        response = await async_client.put(
            f"{settings.API_V1_STR}/items/{sample_item_id}",
            headers=manager_user_token_headers,
            json=update_data,
        )
        assert response.status_code == 200
        assert response.json()["title"] == update_data["title"]

    @pytest.mark.asyncio
    async def test_analyst_cannot_update_item(
        self,
        async_client: AsyncClient,
        analyst_user_token_headers: dict[str, str],
        sample_item_id: str,
    ) -> None:
        """ANALYST should get 403"""
        update_data = {"title": "Analyst Update", "description": "Should fail"}
        response = await async_client.put(
            f"{settings.API_V1_STR}/items/{sample_item_id}",
            headers=analyst_user_token_headers,
            json=update_data,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_viewer_cannot_update_item(
        self,
        async_client: AsyncClient,
        viewer_user_token_headers: dict[str, str],
        sample_item_id: str,
    ) -> None:
        """VIEWER should get 403"""
        update_data = {"title": "Viewer Update", "description": "Should fail"}
        response = await async_client.put(
            f"{settings.API_V1_STR}/items/{sample_item_id}",
            headers=viewer_user_token_headers,
            json=update_data,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_update_item(
        self, async_client: AsyncClient, sample_item_id: str
    ) -> None:
        """Unauthenticated request should get 401"""
        update_data = {"title": "Hacker Update", "description": "Should fail"}
        response = await async_client.put(
            f"{settings.API_V1_STR}/items/{sample_item_id}", json=update_data
        )
        assert response.status_code == 401


class TestItemDeleteEndpoint:
    """Test DELETE /api/v1/items/{id} - requires OWNER or MANAGER role"""

    async def _create_deletable_item(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> str:
        """Helper to create an item for deletion (async)"""
        item_data = {"title": "To Delete", "description": "Will be deleted"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/items/",
            headers=owner_user_token_headers,
            json=item_data,
        )
        return response.json()["id"]

    @pytest.mark.asyncio
    async def test_owner_can_delete_item(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER can delete item"""
        item_id = await self._create_deletable_item(
            async_client, owner_user_token_headers
        )
        response = await async_client.delete(
            f"{settings.API_V1_STR}/items/{item_id}", headers=owner_user_token_headers
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_manager_can_delete_item(
        self,
        async_client: AsyncClient,
        manager_user_token_headers: dict[str, str],
        owner_user_token_headers: dict[str, str],
    ) -> None:
        """MANAGER can delete item"""
        item_id = await self._create_deletable_item(
            async_client, owner_user_token_headers
        )
        response = await async_client.delete(
            f"{settings.API_V1_STR}/items/{item_id}",
            headers=manager_user_token_headers,
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_analyst_cannot_delete_item(
        self,
        async_client: AsyncClient,
        analyst_user_token_headers: dict[str, str],
        owner_user_token_headers: dict[str, str],
    ) -> None:
        """ANALYST should get 403"""
        item_id = await self._create_deletable_item(
            async_client, owner_user_token_headers
        )
        response = await async_client.delete(
            f"{settings.API_V1_STR}/items/{item_id}",
            headers=analyst_user_token_headers,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_viewer_cannot_delete_item(
        self,
        async_client: AsyncClient,
        viewer_user_token_headers: dict[str, str],
        owner_user_token_headers: dict[str, str],
    ) -> None:
        """VIEWER should get 403"""
        item_id = await self._create_deletable_item(
            async_client, owner_user_token_headers
        )
        response = await async_client.delete(
            f"{settings.API_V1_STR}/items/{item_id}", headers=viewer_user_token_headers
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_delete_item(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """Unauthenticated request should get 401"""
        item_id = await self._create_deletable_item(
            async_client, owner_user_token_headers
        )
        response = await async_client.delete(f"{settings.API_V1_STR}/items/{item_id}")
        assert response.status_code == 401
