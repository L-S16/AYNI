"""
Backend Analytics Tests for Story 3.6: Multi-Location Dashboard View Toggle,
Story 5.1: Annual Dashboard Backend API, and Story 5.3: Monthly Dashboard Backend API.

Tests for dashboard analytics endpoints with location filtering.
Covers AC#1-7 (Story 3.6), AC#1-6 (Story 5.1): annual dashboard with real aggregates,
and AC#1-10 (Story 5.3): monthly dashboard with daily data points.
"""

from datetime import datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token, get_password_hash
from app.models import (
    AggregateDaily,
    AggregateMonthly,
    Company,
    Location,
    Tenant,
    User,
    UserRole,
)
from tests.utils.utils import random_email


def random_rut() -> str:
    """Generate a unique random RUT for testing."""
    import uuid

    # Use UUID to create unique numeric part
    unique_id = str(uuid.uuid4().int)[:8]
    return f"{unique_id}-{unique_id[0]}"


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
        identifier=random_rut(),
        country="Chile",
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
        identifier=random_rut(),
        country="Chile",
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
        identifier=random_rut(),
        country="Chile",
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
        identifier=random_rut(),
        country="Chile",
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
        identifier=random_rut(),
        country="Chile",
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
        identifier=random_rut(),
        country="Chile",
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
        identifier=random_rut(),
        country="Chile",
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
        identifier=random_rut(),
        country="Chile",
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


# =============================================================================
# Story 5.1: Annual Dashboard Backend API Integration Tests
# =============================================================================


@pytest.mark.asyncio
async def test_annual_dashboard_returns_200_with_valid_auth(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#1 (Story 5.1): Test GET /analytics/dashboard/annual returns 200
    with valid authentication.
    """
    # Create tenant
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    # Create user
    user = User(
        email="annual_test1@example.com",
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
        name="Annual Test Company",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Create location
    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/annual?company_id={company.id}&year=2024",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()

    # Verify response structure
    assert data["status"] == "success"
    assert "data" in data


@pytest.mark.asyncio
async def test_annual_dashboard_returns_12_months(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#1 (Story 5.1): Test annual dashboard returns exactly 12 monthly cards.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email="annual_test2@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="12 Months Test Company",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/annual?company_id={company.id}&year=2024",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]

    # AC#1: Verify 12 months returned
    assert len(data["months"]) == 12

    # Verify month numbers are 1-12
    month_numbers = [m["month"] for m in data["months"]]
    assert month_numbers == list(range(1, 13))

    # Verify Spanish month names
    assert data["months"][0]["month_name"] == "Enero"
    assert data["months"][11]["month_name"] == "Diciembre"


@pytest.mark.asyncio
async def test_annual_dashboard_summary_metrics(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#2 (Story 5.1): Test annual dashboard includes 3 summary metrics.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email="annual_test3@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Summary Metrics Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/annual?company_id={company.id}&year=2024",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]

    # AC#2: Verify 3 summary metrics
    assert "summary" in data
    summary_keys = [m["key"] for m in data["summary"]]
    assert "total_annual_revenue" in summary_keys
    assert "annual_growth_pct" in summary_keys
    assert "avg_monthly_revenue" in summary_keys

    # Verify summary metric structure
    for metric in data["summary"]:
        assert "key" in metric
        assert "label" in metric
        assert "value" in metric
        assert "formatted" in metric
        assert "alert_level" in metric


@pytest.mark.asyncio
async def test_annual_dashboard_cache_header(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#5 (Story 5.1): Test X-Cache header is returned (HIT or MISS).
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email="cache_test@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Cache Test Company",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/annual?company_id={company.id}&year=2024",
        headers=headers,
    )

    assert response.status_code == 200

    # AC#5: Verify X-Cache header exists and is HIT or MISS
    assert "X-Cache" in response.headers
    assert response.headers["X-Cache"] in ["HIT", "MISS"]


@pytest.mark.asyncio
async def test_annual_dashboard_location_filtering(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#3 (Story 5.1): Test location_id parameter filters data.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email="location_filter_test@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Location Filter Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location1 = Location(
        company_id=company.id,
        name="Casa Matriz",
        address="Address 1",
        is_primary=True,
    )
    location2 = Location(
        company_id=company.id,
        name="Sucursal 1",
        address="Address 2",
    )
    async_db.add_all([location1, location2])
    await async_db.commit()
    await async_db.refresh(location1)
    await async_db.refresh(location2)

    headers = get_auth_headers(user)

    # Request company-level view
    response1 = await async_client.get(
        f"/api/v1/analytics/dashboard/annual?company_id={company.id}&year=2024",
        headers=headers,
    )
    assert response1.status_code == 200
    data1 = response1.json()["data"]
    assert data1["location_id"] is None

    # AC#3: Request location-level view
    response2 = await async_client.get(
        f"/api/v1/analytics/dashboard/annual?company_id={company.id}&year=2024&location_id={location2.id}",
        headers=headers,
    )
    assert response2.status_code == 200
    data2 = response2.json()["data"]
    assert data2["location_id"] == location2.id
    # Locations should be None for location-level view
    assert data2["locations"] is None


@pytest.mark.asyncio
async def test_annual_dashboard_empty_months_handling(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#4 (Story 5.1): Test months with no data return has_data: false.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email="empty_months_test@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Empty Months Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Query for a year with no aggregate data
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/annual?company_id={company.id}&year=2020",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]

    # AC#4: All 12 months returned, but with has_data: false
    for month in data["months"]:
        assert month["has_data"] is False
        assert month["revenue"] == 0.0
        assert month["transaction_count"] == 0


@pytest.mark.asyncio
async def test_annual_dashboard_with_aggregate_data(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#1 (Story 5.1): Test annual dashboard with seeded aggregate data.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email="aggregate_test@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Aggregate Data Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Seed aggregate data for January and February 2024
    # Note: use naive datetimes to match model's datetime.utcnow default factory
    jan_aggregate = AggregateMonthly(
        company_id=company.id,
        location_id=location.id,
        period_start=datetime(2024, 1, 1),  # Naive datetime
        revenue_sum=1000000.0,
        transaction_count=100,
        avg_transaction_value=10000.0,
    )
    feb_aggregate = AggregateMonthly(
        company_id=company.id,
        location_id=location.id,
        period_start=datetime(2024, 2, 1),  # Naive datetime
        revenue_sum=1200000.0,  # 20% growth
        transaction_count=120,
        avg_transaction_value=10000.0,
    )
    async_db.add_all([jan_aggregate, feb_aggregate])
    await async_db.commit()

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/annual?company_id={company.id}&year=2024",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]

    # Verify January and February have data
    jan = data["months"][0]
    feb = data["months"][1]

    assert jan["has_data"] is True
    assert jan["revenue"] == 1000000.0
    assert jan["month_name"] == "Enero"

    assert feb["has_data"] is True
    assert feb["revenue"] == 1200000.0
    assert feb["month_name"] == "Febrero"

    # Verify growth calculation (20% growth)
    assert feb["growth_pct"] == 20.0
    assert feb["growth_direction"] == "up"
    assert feb["alert_level"] == "success"

    # Verify total annual revenue in summary
    total_revenue = data["summary"][0]  # total_annual_revenue
    assert total_revenue["value"] == 2200000.0
    assert total_revenue["formatted"] == "$2.200.000"


@pytest.mark.asyncio
async def test_annual_dashboard_idor_protection(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    Security: Test IDOR protection - users cannot access other tenant's dashboard.
    """
    # Create tenant A
    tenant_a = Tenant()
    async_db.add(tenant_a)
    await async_db.commit()
    await async_db.refresh(tenant_a)

    # Create user A
    user_a = User(
        email="idor_user_a@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant_a.id,
    )
    async_db.add(user_a)
    await async_db.commit()
    await async_db.refresh(user_a)

    # Create company A
    company_a = Company(
        name="Company A IDOR",
        tenant_id=tenant_a.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company_a)
    await async_db.commit()
    await async_db.refresh(company_a)

    # Create tenant B
    tenant_b = Tenant()
    async_db.add(tenant_b)
    await async_db.commit()
    await async_db.refresh(tenant_b)

    # Create company B (different tenant)
    company_b = Company(
        name="Company B IDOR",
        tenant_id=tenant_b.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company_b)
    await async_db.commit()
    await async_db.refresh(company_b)

    # User A tries to access Company B's dashboard
    headers_a = get_auth_headers(user_a)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/annual?company_id={company_b.id}&year=2024",
        headers=headers_a,
    )

    # Should return 404 (preferred for security) or 403
    assert response.status_code in [403, 404]


@pytest.mark.asyncio
async def test_annual_dashboard_requires_auth(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    Security: Test that endpoint requires authentication.
    """
    response = await async_client.get(
        "/api/v1/analytics/dashboard/annual?company_id=1&year=2024"
    )

    # Should return 401 Unauthorized
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_annual_dashboard_default_year(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    Test that year defaults to current year when not provided.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email="default_year_test@example.com",
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Default Year Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()

    # Make request without year parameter
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/annual?company_id={company.id}",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]

    # Should default to current year
    current_year = datetime.now().year
    assert data["year"] == current_year


# =============================================================================
# Story 5.3: Monthly Dashboard Backend API Integration Tests
# =============================================================================


@pytest.mark.asyncio
async def test_monthly_dashboard_returns_200_with_valid_auth(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#1 (Story 5.3): Test GET /analytics/dashboard/monthly returns 200
    with valid authentication.
    """
    # Create tenant
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    # Create user
    user = User(
        email=random_email(),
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
        name="Monthly Test Company",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Create location
    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}&year=2025&month=12",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()

    # Verify response structure
    assert data["status"] == "success"
    assert "data" in data


@pytest.mark.asyncio
async def test_monthly_dashboard_returns_daily_data_points(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#2 (Story 5.3): Test monthly dashboard returns daily data points.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email=random_email(),
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Daily Data Test Company",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Make request for December 2025 (31 days)
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}&year=2025&month=12",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]

    # AC#2: Verify daily data points returned
    assert "daily_data" in data
    # December has 31 days
    assert len(data["daily_data"]) == 31

    # Verify structure of daily data
    first_day = data["daily_data"][0]
    assert "date" in first_day
    assert "day_of_week" in first_day
    assert "revenue" in first_day
    assert "revenue_formatted" in first_day
    assert "transactions" in first_day
    assert "avg_ticket" in first_day
    assert "has_data" in first_day

    # First day should be December 1st
    assert first_day["date"] == "2025-12-01"
    # December 1st 2025 is Monday
    assert first_day["day_of_week"] == "Lunes"


@pytest.mark.asyncio
async def test_monthly_dashboard_cache_header(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#7 (Story 5.3): Test X-Cache header is returned (HIT or MISS).
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email=random_email(),
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Monthly Cache Test Company",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}&year=2025&month=6",
        headers=headers,
    )

    assert response.status_code == 200

    # AC#7: Verify X-Cache header exists and is HIT or MISS
    assert "X-Cache" in response.headers
    assert response.headers["X-Cache"] in ["HIT", "MISS"]


@pytest.mark.asyncio
async def test_monthly_dashboard_location_filtering(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#5 (Story 5.3): Test location_id parameter filters data.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email=random_email(),
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Monthly Location Filter Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location1 = Location(
        company_id=company.id,
        name="Casa Matriz",
        address="Address 1",
        is_primary=True,
    )
    location2 = Location(
        company_id=company.id,
        name="Sucursal 1",
        address="Address 2",
    )
    async_db.add_all([location1, location2])
    await async_db.commit()
    await async_db.refresh(location1)
    await async_db.refresh(location2)

    headers = get_auth_headers(user)

    # Request company-level view
    response1 = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}&year=2025&month=6",
        headers=headers,
    )
    assert response1.status_code == 200
    data1 = response1.json()["data"]
    assert data1["location_id"] is None

    # AC#5: Request location-level view
    response2 = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}&year=2025&month=6&location_id={location2.id}",
        headers=headers,
    )
    assert response2.status_code == 200
    data2 = response2.json()["data"]
    assert data2["location_id"] == location2.id
    # Location comparison should be None for location-level view
    assert data2["location_comparison"] is None


@pytest.mark.asyncio
async def test_monthly_dashboard_empty_days(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#8 (Story 5.3): Test days with no data return has_data: false.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email=random_email(),
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Monthly Empty Days Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Query for a month with no aggregate data
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}&year=2020&month=6",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]

    # AC#8: All days returned, but with has_data: false
    for day in data["daily_data"]:
        assert day["has_data"] is False
        assert day["revenue"] == 0.0
        assert day["transactions"] == 0


@pytest.mark.asyncio
async def test_monthly_dashboard_summary_metrics(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#1 (Story 5.3): Test monthly dashboard includes 3 summary metrics.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email=random_email(),
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Monthly Summary Metrics Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}&year=2025&month=6",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]

    # AC#1: Verify 3 summary metrics
    assert "summary" in data
    summary_keys = [m["key"] for m in data["summary"]]
    assert "total_monthly_revenue" in summary_keys
    assert "monthly_growth_pct" in summary_keys
    assert "avg_ticket" in summary_keys

    # Verify summary metric structure
    for metric in data["summary"]:
        assert "key" in metric
        assert "label" in metric
        assert "value" in metric
        assert "formatted" in metric


@pytest.mark.asyncio
async def test_monthly_dashboard_with_aggregate_data(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#2 (Story 5.3): Test monthly dashboard with seeded daily aggregate data.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email=random_email(),
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Monthly Aggregate Data Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Seed daily aggregate data for June 1-2, 2025
    # Note: use naive datetimes to match model's datetime.utcnow default factory
    day1_aggregate = AggregateDaily(
        company_id=company.id,
        location_id=location.id,
        period_start=datetime(2025, 6, 1),  # Naive datetime
        revenue_sum=500000.0,
        transaction_count=50,
        avg_transaction_value=10000.0,
    )
    day2_aggregate = AggregateDaily(
        company_id=company.id,
        location_id=location.id,
        period_start=datetime(2025, 6, 2),  # Naive datetime
        revenue_sum=600000.0,  # 20% growth
        transaction_count=55,
        avg_transaction_value=10909.09,
    )
    async_db.add_all([day1_aggregate, day2_aggregate])
    await async_db.commit()

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}&year=2025&month=6",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]

    # Verify June 1st and 2nd have data
    day1 = data["daily_data"][0]
    day2 = data["daily_data"][1]

    assert day1["has_data"] is True
    assert day1["revenue"] == 500000.0
    assert day1["date"] == "2025-06-01"
    # June 1st 2025 is Sunday
    assert day1["day_of_week"] == "Domingo"

    assert day2["has_data"] is True
    assert day2["revenue"] == 600000.0
    assert day2["date"] == "2025-06-02"
    # June 2nd 2025 is Monday
    assert day2["day_of_week"] == "Lunes"

    # Verify growth calculation (20% growth)
    assert day2["vs_prev_day_pct"] == 20.0

    # Verify total monthly revenue in summary
    total_revenue_metric = next(
        m for m in data["summary"] if m["key"] == "total_monthly_revenue"
    )
    assert total_revenue_metric["value"] == 1100000.0
    assert total_revenue_metric["formatted"] == "$1.100.000"


@pytest.mark.asyncio
async def test_monthly_dashboard_idor_protection(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    Security: Test IDOR protection - users cannot access other tenant's monthly dashboard.
    """
    # Create tenant A
    tenant_a = Tenant()
    async_db.add(tenant_a)
    await async_db.commit()
    await async_db.refresh(tenant_a)

    # Create user A
    user_a = User(
        email=random_email(),
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant_a.id,
    )
    async_db.add(user_a)
    await async_db.commit()
    await async_db.refresh(user_a)

    # Create company A
    company_a = Company(
        name="Monthly Company A IDOR",
        tenant_id=tenant_a.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company_a)
    await async_db.commit()
    await async_db.refresh(company_a)

    # Create tenant B
    tenant_b = Tenant()
    async_db.add(tenant_b)
    await async_db.commit()
    await async_db.refresh(tenant_b)

    # Create company B (different tenant)
    company_b = Company(
        name="Monthly Company B IDOR",
        tenant_id=tenant_b.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company_b)
    await async_db.commit()
    await async_db.refresh(company_b)

    # User A tries to access Company B's dashboard
    headers_a = get_auth_headers(user_a)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company_b.id}&year=2025&month=6",
        headers=headers_a,
    )

    # Should return 404 (preferred for security) or 403
    assert response.status_code in [403, 404]


@pytest.mark.asyncio
async def test_monthly_dashboard_requires_auth(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    Security: Test that monthly endpoint requires authentication.
    """
    response = await async_client.get(
        "/api/v1/analytics/dashboard/monthly?company_id=1&year=2025&month=6"
    )

    # Should return 401 Unauthorized
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_monthly_dashboard_default_year_and_month(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    Test that year and month default to current values when not provided.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email=random_email(),
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Monthly Default Year Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()

    # Make request without year and month parameters
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]

    # Should default to current year and month
    now = datetime.now()
    assert data["year"] == now.year
    assert data["month"] == now.month


@pytest.mark.asyncio
async def test_monthly_dashboard_spanish_month_name(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#1 (Story 5.3): Test monthly dashboard returns Spanish month name.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email=random_email(),
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Monthly Spanish Month Name Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()

    # Make request for December
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}&year=2025&month=12",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]

    # AC#1: Verify Spanish month name
    assert data["month"] == 12
    assert data["month_name"] == "Diciembre"


@pytest.mark.asyncio
async def test_monthly_dashboard_top_products(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#3 (Story 5.3): Test monthly dashboard returns top products (limited to 10).
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email=random_email(),
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Monthly Top Products Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Make request
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}&year=2025&month=6",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()["data"]

    # AC#3: Verify top_products array exists
    assert "top_products" in data
    # Should be an empty list if no transactions
    assert isinstance(data["top_products"], list)
    # Max 10 products
    assert len(data["top_products"]) <= 10


@pytest.mark.asyncio
async def test_monthly_dashboard_month_bounds(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    Test that month parameter is validated to be 1-12.
    """
    # Setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    user = User(
        email=random_email(),
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    company = Company(
        name="Monthly Bounds Test",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    location = Location(
        company_id=company.id,
        name="Main Location",
        address="Address 1",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()

    headers = get_auth_headers(user)

    # Invalid month (0)
    response_0 = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}&year=2025&month=0",
        headers=headers,
    )
    assert response_0.status_code == 422

    # Invalid month (13)
    response_13 = await async_client.get(
        f"/api/v1/analytics/dashboard/monthly?company_id={company.id}&year=2025&month=13",
        headers=headers,
    )
    assert response_13.status_code == 422
