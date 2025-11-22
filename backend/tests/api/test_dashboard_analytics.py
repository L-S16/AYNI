"""
Backend Analytics Tests for Story 3.6: Multi-Location Dashboard View Toggle

Tests for dashboard analytics endpoint with location filtering.
Covers AC#1-7: company-level view, location-level view, single-location handling, etc.
"""

from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token, get_password_hash
from app.models import Company, Location, Tenant, User, UserRole


def get_auth_headers(user: User) -> dict[str, str]:
    """Create auth headers for a user."""
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=str(user.id),
        expires_delta=access_token_expires,
        tenant_id=user.tenant_id,
        role=user.role.value,
        email=user.email,
    )
    return {"Authorization": f"Bearer {access_token}"}


@pytest.mark.asyncio
async def test_dashboard_company_level_multi_location(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#1: Test GET /analytics/dashboard with no location_id returns company-level
    aggregates and location_breakdown array for multi-location company.
    """
    # Create tenant
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    # Create user
    user = User(
        email="test@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    # Create company
    company = Company(
        name="Test Company",
        tenant_id=tenant.id,
        rut="12345678-9",
        business_name="Test Company SA",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Create 3 locations
    location1 = Location(
        company_id=company.id, name="Casa Matriz", address="Address 1", is_primary=True
    )
    location2 = Location(company_id=company.id, name="Sucursal 1", address="Address 2")
    location3 = Location(company_id=company.id, name="Sucursal 2", address="Address 3")
    async_db.add_all([location1, location2, location3])
    await async_db.commit()
    await async_db.refresh(location1)
    await async_db.refresh(location2)
    await async_db.refresh(location3)

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard?company_id={company.id}", headers=headers
    )

    assert response.status_code == 200
    data = response.json()

    # Verify response structure
    assert data["status"] == "success"
    assert "data" in data

    # Verify company-level data
    dashboard_data = data["data"]
    assert dashboard_data["company_id"] == company.id
    assert dashboard_data["location_id"] is None
    assert dashboard_data["location_count"] == 3
    assert dashboard_data["location_name"] is None

    # Verify metrics exist
    assert "metrics" in dashboard_data
    metrics = dashboard_data["metrics"]
    assert "revenue" in metrics
    assert "transaction_count" in metrics
    assert "avg_transaction" in metrics
    assert "growth_pct" in metrics

    # AC#1: Verify location breakdown exists and has 3 locations
    assert "location_breakdown" in dashboard_data
    assert dashboard_data["location_breakdown"] is not None
    assert len(dashboard_data["location_breakdown"]) == 3

    # Verify breakdown structure
    breakdown = dashboard_data["location_breakdown"]
    for loc in breakdown:
        assert "id" in loc
        assert "name" in loc
        assert "is_primary" in loc
        assert "revenue" in loc
        assert "transaction_count" in loc
        assert "avg_transaction" in loc
        assert "growth_pct" in loc

    # Verify primary location appears in breakdown
    primary_locations = [loc for loc in breakdown if loc["is_primary"]]
    assert len(primary_locations) == 1
    assert primary_locations[0]["name"] == "Casa Matriz"


@pytest.mark.asyncio
async def test_dashboard_location_level_filtered(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#2: Test GET /analytics/dashboard?location_id=X returns metrics filtered
    to specific location. location_breakdown should be null.
    """
    # Create tenant
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    # Create user
    user = User(
        email="test2@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    # Create company
    company = Company(
        name="Test Company 2",
        tenant_id=tenant.id,
        rut="22222222-2",
        business_name="Test Company 2 SA",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Create 2 locations
    location1 = Location(
        company_id=company.id, name="Casa Matriz", address="Address 1", is_primary=True
    )
    location2 = Location(company_id=company.id, name="Sucursal 1", address="Address 2")
    async_db.add_all([location1, location2])
    await async_db.commit()
    await async_db.refresh(location1)
    await async_db.refresh(location2)

    # Make request with location_id
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard?company_id={company.id}&location_id={location2.id}",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()

    # Verify response structure
    assert data["status"] == "success"
    dashboard_data = data["data"]

    # AC#2: Verify location-level data
    assert dashboard_data["company_id"] == company.id
    assert dashboard_data["location_id"] == location2.id
    assert dashboard_data["location_name"] == "Sucursal 1"

    # AC#2: Verify location_breakdown is null for location-level view
    assert dashboard_data["location_breakdown"] is None

    # Verify metrics exist (filtered to location)
    assert "metrics" in dashboard_data
    metrics = dashboard_data["metrics"]
    assert metrics["revenue"] > 0
    assert metrics["transaction_count"] > 0


@pytest.mark.asyncio
async def test_dashboard_single_location_company(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#3: Test company with only 1 location returns location_breakdown as null
    (simplified response).
    """
    # Create tenant
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    # Create user
    user = User(
        email="test3@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    # Create company
    company = Company(
        name="Single Location Co",
        tenant_id=tenant.id,
        rut="33333333-3",
        business_name="Single Location Co SA",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Create only 1 location
    location1 = Location(
        company_id=company.id,
        name="Only Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location1)
    await async_db.commit()
    await async_db.refresh(location1)

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard?company_id={company.id}", headers=headers
    )

    assert response.status_code == 200
    data = response.json()

    dashboard_data = data["data"]

    # AC#3: Verify single location company has null breakdown
    assert dashboard_data["location_count"] == 1
    assert dashboard_data["location_breakdown"] is None


@pytest.mark.asyncio
async def test_dashboard_invalid_location_id(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    Test GET /analytics/dashboard with invalid location_id returns 404.
    """
    # Create tenant
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    # Create user
    user = User(
        email="test4@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    # Create company
    company = Company(
        name="Test Company 4",
        tenant_id=tenant.id,
        rut="44444444-4",
        business_name="Test Company 4 SA",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Create location
    location1 = Location(
        company_id=company.id, name="Location 1", address="Address 1", is_primary=True
    )
    async_db.add(location1)
    await async_db.commit()
    await async_db.refresh(location1)

    # Make request with non-existent location_id
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard?company_id={company.id}&location_id=99999",
        headers=headers,
    )

    # Should return 404 for invalid location
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_dashboard_demo_company_support(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#7: Test demo company (is_demo=true) returns location breakdown for
    3 demo locations.
    """
    # Create tenant
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    # Create user
    user = User(
        email="demo@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    # Create demo company
    company = Company(
        name="Demo - Restaurant",
        tenant_id=tenant.id,
        rut="55555555-5",
        business_name="Demo Restaurant SA",
        is_demo=True,
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Create 3 demo locations (as created by demo service)
    location1 = Location(
        company_id=company.id,
        name=f"{company.name} - Casa Matriz",
        address="Address 1",
        is_primary=True,
    )
    location2 = Location(
        company_id=company.id, name=f"{company.name} - Sucursal 1", address="Address 2"
    )
    location3 = Location(
        company_id=company.id, name=f"{company.name} - Sucursal 2", address="Address 3"
    )
    async_db.add_all([location1, location2, location3])
    await async_db.commit()
    await async_db.refresh(location1)
    await async_db.refresh(location2)
    await async_db.refresh(location3)

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard?company_id={company.id}", headers=headers
    )

    assert response.status_code == 200
    data = response.json()

    dashboard_data = data["data"]

    # AC#7: Verify demo company has 3 locations
    assert dashboard_data["location_count"] == 3
    assert dashboard_data["location_breakdown"] is not None
    assert len(dashboard_data["location_breakdown"]) == 3


@pytest.mark.asyncio
async def test_dashboard_url_state_persistence(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#4: Test that location_id persists in response and can be used for
    subsequent requests (simulates URL state persistence).
    """
    # Create tenant
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    # Create user
    user = User(
        email="test5@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    # Create company
    company = Company(
        name="Test Company 5",
        tenant_id=tenant.id,
        rut="66666666-6",
        business_name="Test Company 5 SA",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Create 2 locations
    location1 = Location(
        company_id=company.id, name="Location 1", address="Address 1", is_primary=True
    )
    location2 = Location(company_id=company.id, name="Location 2", address="Address 2")
    async_db.add_all([location1, location2])
    await async_db.commit()
    await async_db.refresh(location1)
    await async_db.refresh(location2)

    headers = get_auth_headers(user)

    # First request: company-level
    response1 = await async_client.get(
        f"/api/v1/analytics/dashboard?company_id={company.id}", headers=headers
    )
    assert response1.status_code == 200
    data1 = response1.json()["data"]
    assert data1["location_id"] is None

    # Second request: with location_id (simulates drill-down)
    response2 = await async_client.get(
        f"/api/v1/analytics/dashboard?company_id={company.id}&location_id={location2.id}",
        headers=headers,
    )
    assert response2.status_code == 200
    data2 = response2.json()["data"]
    assert data2["location_id"] == location2.id

    # AC#4: Verify location_id is maintained in response
    assert data2["location_name"] == "Location 2"

    # Third request: back to company-level (simulates "View All Locations" click)
    response3 = await async_client.get(
        f"/api/v1/analytics/dashboard?company_id={company.id}", headers=headers
    )
    assert response3.status_code == 200
    data3 = response3.json()["data"]
    assert data3["location_id"] is None


@pytest.mark.asyncio
async def test_dashboard_rls_enforcement(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    Test RLS enforcement: users cannot access other tenant's locations.
    User A cannot access Company B's dashboard data.
    """
    # Create tenant A
    tenant_a = Tenant()
    async_db.add(tenant_a)
    await async_db.commit()
    await async_db.refresh(tenant_a)

    # Create user A
    user_a = User(
        email="usera@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant_a.id,
    )
    async_db.add(user_a)
    await async_db.commit()
    await async_db.refresh(user_a)

    # Create company A (belongs to tenant A)
    company_a = Company(
        name="Company A",
        tenant_id=tenant_a.id,
        rut="77777777-7",
        business_name="Company A SA",
    )
    async_db.add(company_a)
    await async_db.commit()
    await async_db.refresh(company_a)

    # Create tenant B
    tenant_b = Tenant()
    async_db.add(tenant_b)
    await async_db.commit()
    await async_db.refresh(tenant_b)

    # Create company B (belongs to tenant B)
    company_b = Company(
        name="Company B",
        tenant_id=tenant_b.id,
        rut="88888888-8",
        business_name="Company B SA",
    )
    async_db.add(company_b)
    await async_db.commit()
    await async_db.refresh(company_b)

    # Create locations for company B
    location_b = Location(
        company_id=company_b.id,
        name="Company B Location",
        address="Address B",
        is_primary=True,
    )
    async_db.add(location_b)
    await async_db.commit()
    await async_db.refresh(location_b)

    # User A tries to access Company B's dashboard (cross-tenant access attempt)
    headers_a = get_auth_headers(user_a)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard?company_id={company_b.id}", headers=headers_a
    )

    # Should return 404 or 403 (not 200) - RLS blocks access
    # The exact status code depends on implementation (404 is preferred to prevent enumeration)
    assert response.status_code in [403, 404]
