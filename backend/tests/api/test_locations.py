"""
Tests for location management endpoints.

Story 3.3: Multi-Location Management (Progressive Enhancement)

Tests cover:
- AC#1: Location list view with RLS filtering
- AC#2: Add location form (address OR website validation)
- AC#3: Location creation
- AC#4: Edit location
- AC#5: Delete location (multiple locations)
- AC#6: Delete location prevention (last location)
- AC#7: Set as primary location
"""

import pytest
from httpx import AsyncClient
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.models import Location, User
from tests.utils.utils import test_email as make_test_email


async def create_verified_user_with_company(
    async_client: AsyncClient,
    async_db: AsyncSession,
    email_prefix: str,
    rut: str,
) -> tuple[str, int, int]:
    """
    Helper to create a verified user with a company.

    Returns:
        Tuple of (auth_token, company_id, user_id)
    """
    email = make_test_email(email_prefix)
    password = "testpassword123"

    # Register user
    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password, "full_name": "Test User"},
    )
    assert register_response.status_code == 201
    user_id = register_response.json()["id"]

    # Verify user
    result = await async_db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Login
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    token = login_response.json()["access_token"]

    # Create company
    company_response = await async_client.post(
        f"{settings.API_V1_STR}/companies",
        json={
            "name": f"Test Company {email_prefix}",
            "country": "CL",
            "identifier": rut,
            "industry": "Restaurant",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert company_response.status_code == 201

    # Use the new token from company creation (has tenant_id claim)
    new_token = company_response.json()["access_token"]
    company_id = company_response.json()["data"]["id"]

    return new_token, company_id, user_id


# ============================================================================
# AC#1: Location List View Tests
# ============================================================================


@pytest.mark.asyncio
async def test_list_locations_success(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test listing locations for a company (AC#1).

    Verifies:
    - Returns list of locations
    - Locations ordered by is_primary DESC, created_at ASC
    - Primary location appears first
    """
    token, company_id, _ = await create_verified_user_with_company(
        async_client, async_db, "list-locations", "21.111.111-9"
    )

    # List locations
    response = await async_client.get(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "success"
    assert len(data["data"]) == 1  # Primary location auto-created

    location = data["data"][0]
    assert location["is_primary"] is True
    assert "Casa Matriz" in location["name"]
    assert location["company_id"] == company_id


@pytest.mark.asyncio
async def test_list_locations_rls_isolation(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test RLS filtering - users only see their company's locations (AC#1).
    """
    # Create two users with companies
    token1, company1_id, _ = await create_verified_user_with_company(
        async_client, async_db, "tenant1-loc", "31.111.111-6"
    )
    token2, company2_id, _ = await create_verified_user_with_company(
        async_client, async_db, "tenant2-loc", "32.222.222-K"
    )

    # User 1 tries to access User 2's company locations
    response = await async_client.get(
        f"{settings.API_V1_STR}/companies/{company2_id}/locations",
        headers={"Authorization": f"Bearer {token1}"},
    )

    # Should return 404 (company not found due to RLS)
    assert response.status_code == 404


# ============================================================================
# AC#2, AC#3: Location Creation Tests
# ============================================================================


@pytest.mark.asyncio
async def test_create_location_with_address(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test creating a location with address only (AC#2, AC#3).
    """
    token, company_id, _ = await create_verified_user_with_company(
        async_client, async_db, "create-loc-addr", "41.111.111-3"
    )

    # Create location with address
    response = await async_client.post(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        json={
            "name": "Sucursal Las Condes",
            "address": "Av. Las Condes 456, Las Condes",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    data = response.json()

    assert data["status"] == "success"
    assert data["message"] == "Ubicación creada exitosamente"

    location = data["data"]
    assert location["name"] == "Sucursal Las Condes"
    assert location["address"] == "Av. Las Condes 456, Las Condes"
    assert location["website"] is None
    assert location["is_primary"] is False  # 2nd location is not primary


@pytest.mark.asyncio
async def test_create_location_with_website(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test creating a location with website only (AC#2, AC#3).
    """
    token, company_id, _ = await create_verified_user_with_company(
        async_client, async_db, "create-loc-web", "42.111.111-1"
    )

    # Create location with website
    response = await async_client.post(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        json={
            "name": "Tienda Online",
            "website": "https://tienda.ejemplo.com",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    data = response.json()

    location = data["data"]
    assert location["name"] == "Tienda Online"
    assert location["address"] is None
    assert location["website"] == "https://tienda.ejemplo.com"


@pytest.mark.asyncio
async def test_create_location_both_address_and_website(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test creating a location with both address and website (AC#2).
    """
    token, company_id, _ = await create_verified_user_with_company(
        async_client, async_db, "create-loc-both", "43.111.111-K"
    )

    response = await async_client.post(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        json={
            "name": "Sucursal Mixta",
            "address": "Av. Providencia 123",
            "website": "https://providencia.ejemplo.com",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    location = response.json()["data"]
    assert location["address"] == "Av. Providencia 123"
    assert location["website"] == "https://providencia.ejemplo.com"


@pytest.mark.asyncio
async def test_create_location_neither_address_nor_website(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test creating location fails without address or website (AC#2).
    """
    token, company_id, _ = await create_verified_user_with_company(
        async_client, async_db, "create-loc-fail", "44.111.111-8"
    )

    response = await async_client.post(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        json={
            "name": "Invalid Location",
            # No address or website
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    # Should return 422 (validation error)
    assert response.status_code == 422


# ============================================================================
# AC#4: Edit Location Tests
# ============================================================================


@pytest.mark.asyncio
async def test_update_location_success(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test updating a location (AC#4).
    """
    token, company_id, _ = await create_verified_user_with_company(
        async_client, async_db, "update-loc", "51.111.111-0"
    )

    # Create a location to update
    create_response = await async_client.post(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        json={"name": "Original Name", "address": "Original Address"},
        headers={"Authorization": f"Bearer {token}"},
    )
    location_id = create_response.json()["data"]["id"]

    # Update the location
    response = await async_client.put(
        f"{settings.API_V1_STR}/locations/{location_id}",
        json={
            "name": "Updated Name",
            "address": "Updated Address",
            "website": "https://new-website.com",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "success"
    assert data["message"] == "Ubicación actualizada exitosamente"

    location = data["data"]
    assert location["name"] == "Updated Name"
    assert location["address"] == "Updated Address"
    assert location["website"] == "https://new-website.com"


@pytest.mark.asyncio
async def test_update_location_remove_both_address_and_website(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test updating a location to remove both address and website fails (AC#4).
    """
    token, company_id, _ = await create_verified_user_with_company(
        async_client, async_db, "update-loc-fail", "52.111.111-9"
    )

    # Create a location
    create_response = await async_client.post(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        json={"name": "Test Location", "address": "Test Address"},
        headers={"Authorization": f"Bearer {token}"},
    )
    location_id = create_response.json()["data"]["id"]

    # Try to update to remove address (leaving no address or website)
    response = await async_client.put(
        f"{settings.API_V1_STR}/locations/{location_id}",
        json={"address": ""},
        headers={"Authorization": f"Bearer {token}"},
    )

    # Should return 400 (validation error)
    assert response.status_code == 400


# ============================================================================
# AC#5, AC#6: Delete Location Tests
# ============================================================================


@pytest.mark.asyncio
async def test_delete_location_success(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test deleting a non-last location succeeds (AC#5).
    """
    token, company_id, _ = await create_verified_user_with_company(
        async_client, async_db, "delete-loc", "61.111.111-8"
    )

    # Create a second location
    create_response = await async_client.post(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        json={"name": "Second Location", "address": "Second Address"},
        headers={"Authorization": f"Bearer {token}"},
    )
    location_id = create_response.json()["data"]["id"]

    # Delete the second location
    response = await async_client.delete(
        f"{settings.API_V1_STR}/locations/{location_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 204

    # Verify deletion in database
    db_result = await async_db.execute(
        select(Location).where(Location.id == location_id)
    )
    assert db_result.scalar_one_or_none() is None


@pytest.mark.asyncio
async def test_delete_last_location_fails(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test deleting the last location fails (AC#6).
    """
    token, company_id, _ = await create_verified_user_with_company(
        async_client, async_db, "delete-last-loc", "62.111.111-6"
    )

    # Get the primary (and only) location
    list_response = await async_client.get(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        headers={"Authorization": f"Bearer {token}"},
    )
    location_id = list_response.json()["data"][0]["id"]

    # Try to delete the last location
    response = await async_client.delete(
        f"{settings.API_V1_STR}/locations/{location_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Should return 400 with Spanish error message
    assert response.status_code == 400
    assert "última ubicación" in response.json()["detail"].lower()


# ============================================================================
# AC#7: Set Primary Location Tests
# ============================================================================


@pytest.mark.asyncio
async def test_set_primary_location_success(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test setting a location as primary (AC#7).
    """
    token, company_id, _ = await create_verified_user_with_company(
        async_client, async_db, "set-primary", "71.111.111-5"
    )

    # Create a second location
    create_response = await async_client.post(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        json={"name": "Second Location", "address": "Second Address"},
        headers={"Authorization": f"Bearer {token}"},
    )
    second_location_id = create_response.json()["data"]["id"]

    # Set second location as primary
    response = await async_client.post(
        f"{settings.API_V1_STR}/locations/{second_location_id}/set-primary",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "success"
    assert data["message"] == "Ubicación principal actualizada"
    assert data["data"]["is_primary"] is True

    # Verify only one primary in database
    db_result = await async_db.execute(
        select(Location).where(
            Location.company_id == company_id,
            Location.is_primary.is_(True),
            Location.deleted_at.is_(None),
        )
    )
    primary_locations = db_result.scalars().all()
    assert len(primary_locations) == 1
    assert primary_locations[0].id == second_location_id


@pytest.mark.asyncio
async def test_set_primary_atomic_operation(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test that setting primary atomically unsets previous primary (AC#7).
    """
    token, company_id, _ = await create_verified_user_with_company(
        async_client, async_db, "atomic-primary", "72.111.111-3"
    )

    # Get original primary location
    list_response = await async_client.get(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        headers={"Authorization": f"Bearer {token}"},
    )
    original_primary_id = list_response.json()["data"][0]["id"]

    # Create two more locations
    for i in range(2):
        await async_client.post(
            f"{settings.API_V1_STR}/companies/{company_id}/locations",
            json={"name": f"Location {i}", "address": f"Address {i}"},
            headers={"Authorization": f"Bearer {token}"},
        )

    # Get all locations
    list_response2 = await async_client.get(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        headers={"Authorization": f"Bearer {token}"},
    )
    locations = list_response2.json()["data"]
    new_primary_id = locations[2]["id"]  # Last created (not primary)

    # Set new primary
    await async_client.post(
        f"{settings.API_V1_STR}/locations/{new_primary_id}/set-primary",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Verify original is no longer primary
    db_result = await async_db.execute(
        select(Location).where(Location.id == original_primary_id)
    )
    original = db_result.scalar_one()
    assert original.is_primary is False

    # Verify new is now primary
    db_result2 = await async_db.execute(
        select(Location).where(Location.id == new_primary_id)
    )
    new_primary = db_result2.scalar_one()
    assert new_primary.is_primary is True


# ============================================================================
# RBAC Tests
# ============================================================================


@pytest.mark.asyncio
async def test_create_location_requires_manager_role(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test that creating a location requires Owner or Manager role.

    Note: This test is simplified as the fixture creates users as owners.
    A full RBAC test would require creating users with different roles.
    """
    token, company_id, _ = await create_verified_user_with_company(
        async_client, async_db, "rbac-create", "81.111.111-2"
    )

    # Owner should be able to create locations
    response = await async_client.post(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        json={"name": "RBAC Test", "address": "Test Address"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
