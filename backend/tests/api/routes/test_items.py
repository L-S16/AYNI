import uuid

import pytest
from httpx import AsyncClient
from sqlmodel import Session

from app.core.config import settings
from tests.utils.item import create_random_item


@pytest.mark.asyncio
async def test_create_item(
    async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test that OWNER can create items."""
    data = {"title": "Foo", "description": "Fighters"}
    response = await async_client.post(
        f"{settings.API_V1_STR}/items/",
        headers=owner_user_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["title"] == data["title"]
    assert content["description"] == data["description"]
    assert "id" in content
    assert "owner_id" in content


@pytest.mark.asyncio
async def test_create_item_as_manager(
    async_client: AsyncClient, manager_user_token_headers: dict[str, str]
) -> None:
    """Test that MANAGER can create items."""
    data = {"title": "Manager Item", "description": "Created by manager"}
    response = await async_client.post(
        f"{settings.API_V1_STR}/items/",
        headers=manager_user_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["title"] == data["title"]
    assert content["description"] == data["description"]
    assert "id" in content
    assert "owner_id" in content


@pytest.mark.asyncio
async def test_create_item_viewer_forbidden(
    async_client: AsyncClient, viewer_user_token_headers: dict[str, str]
) -> None:
    """Test that VIEWER gets 403 when trying to create items."""
    data = {"title": "Foo", "description": "Fighters"}
    response = await async_client.post(
        f"{settings.API_V1_STR}/items/",
        headers=viewer_user_token_headers,
        json=data,
    )
    assert response.status_code == 403
    content = response.json()
    assert "Insufficient permissions" in content["detail"]


@pytest.mark.asyncio
async def test_create_item_analyst_forbidden(
    async_client: AsyncClient, analyst_user_token_headers: dict[str, str]
) -> None:
    """Test that ANALYST gets 403 when trying to create items."""
    data = {"title": "Foo", "description": "Fighters"}
    response = await async_client.post(
        f"{settings.API_V1_STR}/items/",
        headers=analyst_user_token_headers,
        json=data,
    )
    assert response.status_code == 403
    content = response.json()
    assert "Insufficient permissions" in content["detail"]


@pytest.mark.asyncio
async def test_read_item(
    async_client: AsyncClient,
    viewer_user_token_headers: dict[str, str],
    viewer_user,
    db: Session,
) -> None:
    """Test that VIEWER can read items (minimum role for read)."""
    item = create_random_item(db, owner_id=viewer_user.id)
    response = await async_client.get(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=viewer_user_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["title"] == item.title
    assert content["description"] == item.description
    assert content["id"] == str(item.id)
    assert content["owner_id"] == str(item.owner_id)


@pytest.mark.asyncio
async def test_read_item_not_found(
    async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test 404 for non-existent item."""
    response = await async_client.get(
        f"{settings.API_V1_STR}/items/{uuid.uuid4()}",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 404
    content = response.json()
    assert content["detail"] == "Item not found"


@pytest.mark.asyncio
async def test_read_items(
    async_client: AsyncClient,
    viewer_user_token_headers: dict[str, str],
    viewer_user,
    db: Session,
) -> None:
    """Test that VIEWER can read items list (minimum role)."""
    create_random_item(db, owner_id=viewer_user.id)
    create_random_item(db, owner_id=viewer_user.id)
    response = await async_client.get(
        f"{settings.API_V1_STR}/items/",
        headers=viewer_user_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert len(content["data"]) >= 2


@pytest.mark.asyncio
async def test_update_item(
    async_client: AsyncClient,
    owner_user_token_headers: dict[str, str],
    owner_user,
    db: Session,
) -> None:
    """Test that OWNER can update items."""
    item = create_random_item(db, owner_id=owner_user.id)
    data = {"title": "Updated title", "description": "Updated description"}
    response = await async_client.put(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=owner_user_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["title"] == data["title"]
    assert content["description"] == data["description"]
    assert content["id"] == str(item.id)
    assert content["owner_id"] == str(item.owner_id)


@pytest.mark.asyncio
async def test_update_item_as_manager(
    async_client: AsyncClient,
    manager_user_token_headers: dict[str, str],
    manager_user,
    db: Session,
) -> None:
    """Test that MANAGER can update items."""
    item = create_random_item(db, owner_id=manager_user.id)
    data = {"title": "Updated by manager", "description": "Manager updated"}
    response = await async_client.put(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=manager_user_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["title"] == data["title"]
    assert content["description"] == data["description"]


@pytest.mark.asyncio
async def test_update_item_not_found(
    async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test 404 when updating non-existent item."""
    data = {"title": "Updated title", "description": "Updated description"}
    response = await async_client.put(
        f"{settings.API_V1_STR}/items/{uuid.uuid4()}",
        headers=owner_user_token_headers,
        json=data,
    )
    assert response.status_code == 404
    content = response.json()
    assert content["detail"] == "Item not found"


@pytest.mark.asyncio
async def test_update_item_analyst_forbidden(
    async_client: AsyncClient,
    analyst_user_token_headers: dict[str, str],
    analyst_user,
    db: Session,
) -> None:
    """Test that ANALYST gets 403 when trying to update items."""
    item = create_random_item(db, owner_id=analyst_user.id)
    data = {"title": "Updated title", "description": "Updated description"}
    response = await async_client.put(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=analyst_user_token_headers,
        json=data,
    )
    assert response.status_code == 403
    content = response.json()
    assert "Insufficient permissions" in content["detail"]


@pytest.mark.asyncio
async def test_update_item_viewer_forbidden(
    async_client: AsyncClient,
    viewer_user_token_headers: dict[str, str],
    viewer_user,
    db: Session,
) -> None:
    """Test that VIEWER gets 403 when trying to update items."""
    item = create_random_item(db, owner_id=viewer_user.id)
    data = {"title": "Updated title", "description": "Updated description"}
    response = await async_client.put(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=viewer_user_token_headers,
        json=data,
    )
    assert response.status_code == 403
    content = response.json()
    assert "Insufficient permissions" in content["detail"]


@pytest.mark.asyncio
async def test_delete_item(
    async_client: AsyncClient,
    owner_user_token_headers: dict[str, str],
    owner_user,
    db: Session,
) -> None:
    """Test that OWNER can delete items."""
    item = create_random_item(db, owner_id=owner_user.id)
    response = await async_client.delete(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["message"] == "Item deleted successfully"


@pytest.mark.asyncio
async def test_delete_item_as_manager(
    async_client: AsyncClient,
    manager_user_token_headers: dict[str, str],
    manager_user,
    db: Session,
) -> None:
    """Test that MANAGER can delete items."""
    item = create_random_item(db, owner_id=manager_user.id)
    response = await async_client.delete(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=manager_user_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["message"] == "Item deleted successfully"


@pytest.mark.asyncio
async def test_delete_item_not_found(
    async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test 404 when deleting non-existent item."""
    response = await async_client.delete(
        f"{settings.API_V1_STR}/items/{uuid.uuid4()}",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 404
    content = response.json()
    assert content["detail"] == "Item not found"


@pytest.mark.asyncio
async def test_delete_item_viewer_forbidden(
    async_client: AsyncClient,
    viewer_user_token_headers: dict[str, str],
    viewer_user,
    db: Session,
) -> None:
    """Test that VIEWER gets 403 when trying to delete items."""
    item = create_random_item(db, owner_id=viewer_user.id)
    response = await async_client.delete(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=viewer_user_token_headers,
    )
    assert response.status_code == 403
    content = response.json()
    assert "Insufficient permissions" in content["detail"]


@pytest.mark.asyncio
async def test_delete_item_analyst_forbidden(
    async_client: AsyncClient,
    analyst_user_token_headers: dict[str, str],
    analyst_user,
    db: Session,
) -> None:
    """Test that ANALYST gets 403 when trying to delete items."""
    item = create_random_item(db, owner_id=analyst_user.id)
    response = await async_client.delete(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=analyst_user_token_headers,
    )
    assert response.status_code == 403
    content = response.json()
    assert "Insufficient permissions" in content["detail"]


@pytest.mark.asyncio
async def test_read_items_as_superuser(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    viewer_user,
    owner_user,
    db: Session,
) -> None:
    """Test that superuser can read ALL items regardless of owner."""
    # Create items for different users
    create_random_item(db, owner_id=viewer_user.id)
    create_random_item(db, owner_id=owner_user.id)

    response = await async_client.get(
        f"{settings.API_V1_STR}/items/",
        headers=async_superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    # Superuser sees all items from all users
    assert len(content["data"]) >= 2
    assert content["count"] >= 2


@pytest.mark.asyncio
async def test_read_items_pagination(
    async_client: AsyncClient,
    owner_user_token_headers: dict[str, str],
    owner_user,
    db: Session,
) -> None:
    """Test pagination with skip and limit parameters."""
    # Create 5 items
    for _ in range(5):
        create_random_item(db, owner_id=owner_user.id)

    # Test limit
    response = await async_client.get(
        f"{settings.API_V1_STR}/items/?limit=2",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert len(content["data"]) <= 2

    # Test skip
    response = await async_client.get(
        f"{settings.API_V1_STR}/items/?skip=2&limit=2",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert len(content["data"]) <= 2


@pytest.mark.asyncio
async def test_read_item_as_superuser(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    owner_user,
    db: Session,
) -> None:
    """Test that superuser can read items regardless of tenant."""
    # Create item owned by regular user
    item = create_random_item(db, owner_id=owner_user.id)

    response = await async_client.get(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=async_superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["id"] == str(item.id)


@pytest.mark.asyncio
async def test_update_item_as_superuser(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    owner_user,
    db: Session,
) -> None:
    """Test that superuser can update items regardless of tenant."""
    # Create item owned by regular user
    item = create_random_item(db, owner_id=owner_user.id)

    data = {"title": "Updated by superuser", "description": "Superuser edit"}
    response = await async_client.put(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=async_superuser_token_headers,
        json=data,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["title"] == data["title"]


@pytest.mark.asyncio
async def test_delete_item_as_superuser(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    owner_user,
    db: Session,
) -> None:
    """Test that superuser can delete items regardless of tenant."""
    # Create item owned by regular user
    item = create_random_item(db, owner_id=owner_user.id)

    response = await async_client.delete(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=async_superuser_token_headers,
    )
    assert response.status_code == 200
    content = response.json()
    assert content["message"] == "Item deleted successfully"
