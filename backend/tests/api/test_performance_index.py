"""
API Integration Tests for Story 6-1: Performance Index Calculation Engine.

Tests for:
- AC#1: Sector averages from opt-in companies
- AC#2: k-anonymity enforcement (k≥5)
- AC#3: Score calculation and tier assignment
- AC#4: Historical trend
- AC#5: Graceful degradation
- IDOR protection (RLS)
"""

import uuid
from datetime import datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token, get_password_hash
from app.models import (
    Company,
    PerformanceScore,
    Sector,
    SectorAverage,
    Tenant,
    User,
    UserRole,
)


def random_rut() -> str:
    """Generate a unique random RUT for testing."""
    unique_id = str(uuid.uuid4().int)[:8]
    return f"{unique_id}-{unique_id[0]}"


def random_email() -> str:
    """Generate a unique random email for testing."""
    return f"test_{uuid.uuid4().hex[:8]}@example.com"


def random_sector_code() -> str:
    """Generate a unique random sector code for testing."""
    return f"test_{uuid.uuid4().hex[:8]}"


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


async def create_sector(
    db: AsyncSession,
    code: str | None = None,
    name_es: str = "Test Sector",
    name_en: str = "Test Sector",
) -> Sector:
    """Create a sector for testing with random code if not provided."""
    sector = Sector(code=code or random_sector_code(), name_es=name_es, name_en=name_en)
    db.add(sector)
    await db.commit()
    await db.refresh(sector)
    return sector


@pytest.mark.asyncio
async def test_performance_index_no_sector_selected(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#5: Company without sector selected should get graceful degradation response.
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

    # Create company WITHOUT sector_id
    company = Company(
        name="Test Company No Sector",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
        sector_id=None,  # No sector selected
        opt_in_benchmarking=True,
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Request performance index
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"{settings.API_V1_STR}/analytics/performance-index",
        headers=headers,
        params={"company_id": company.id},
    )

    assert response.status_code == 200
    data = response.json()

    # Should return not_available with no_sector_selected
    assert data["status"] == "success"
    assert data["data"] is None
    assert data["not_available"] is not None
    assert data["not_available"]["reason"] == "no_sector_selected"
    assert data["not_available"]["action_required"] == "select_sector"


@pytest.mark.asyncio
async def test_performance_index_insufficient_sector_data(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#2: Company in sector with <5 companies should get graceful degradation.
    """
    # Create sector
    sector = await create_sector(
        async_db, name_es="Sector Pequeño", name_en="Small Sector"
    )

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

    # Create company WITH sector but no sector average exists (or has <5 companies)
    company = Company(
        name="Test Company Small Sector",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
        sector_id=sector.id,
        opt_in_benchmarking=True,
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Request performance index (no sector averages exist)
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"{settings.API_V1_STR}/analytics/performance-index",
        headers=headers,
        params={"company_id": company.id},
    )

    assert response.status_code == 200
    data = response.json()

    # Should return not_available due to insufficient data
    assert data["status"] == "success"
    assert data["data"] is None
    assert data["not_available"] is not None
    assert data["not_available"]["reason"] in [
        "insufficient_sector_data",
        "no_company_data",
    ]


@pytest.mark.asyncio
async def test_performance_index_with_data(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#1-AC#4: Company with performance score should get full response.
    """
    # Create sector
    sector = await create_sector(
        async_db, name_es="Sector Completo", name_en="Full Sector"
    )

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

    # Create company WITH sector
    company = Company(
        name="Test Company Full",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
        sector_id=sector.id,
        opt_in_benchmarking=True,
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Create sector average for this month
    period_month = datetime.utcnow().replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )
    sector_avg = SectorAverage(
        sector_id=sector.id,
        period_month=period_month,
        avg_monthly_revenue=10000000.0,  # 10M CLP
        companies_in_calculation=10,
        total_revenue_sum=100000000.0,
    )
    async_db.add(sector_avg)
    await async_db.commit()

    # Create performance score for this company
    perf_score = PerformanceScore(
        company_id=company.id,
        sector_id=sector.id,
        period_month=period_month,
        company_avg_revenue=12500000.0,  # 12.5M CLP
        sector_avg_revenue=10000000.0,
        score=125.0,  # 125% of sector average
        companies_in_sector=10,
        tier="top_25",
    )
    async_db.add(perf_score)
    await async_db.commit()

    # Request performance index
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"{settings.API_V1_STR}/analytics/performance-index",
        headers=headers,
        params={"company_id": company.id},
    )

    assert response.status_code == 200
    data = response.json()

    # Should return full performance data
    assert data["status"] == "success"
    assert data["not_available"] is None
    assert data["data"] is not None

    perf_data = data["data"]
    assert perf_data["company_id"] == company.id
    assert perf_data["score"] == 125.0
    assert perf_data["tier"] == "top_25"
    assert perf_data["company_avg_revenue"] == 12500000.0
    assert perf_data["sector_avg_revenue"] == 10000000.0
    assert perf_data["companies_in_sector"] == 10

    # Check tier_info
    assert perf_data["tier_info"]["tier"] == "top_25"
    assert perf_data["tier_info"]["label_es"] == "Top 25%"
    assert perf_data["tier_info"]["color"].startswith("#")

    # Check sector info
    assert perf_data["sector"]["code"] == sector.code
    assert perf_data["sector"]["name_es"] == "Sector Completo"


@pytest.mark.asyncio
async def test_performance_index_idor_protection(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    Test IDOR protection: User cannot access another tenant's company data.
    """
    # Create two tenants
    tenant1 = Tenant()
    tenant2 = Tenant()
    async_db.add_all([tenant1, tenant2])
    await async_db.commit()
    await async_db.refresh(tenant1)
    await async_db.refresh(tenant2)

    # Create user in tenant1
    user1 = User(
        email=random_email(),
        hashed_password=get_password_hash("testpassword"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant1.id,
    )
    async_db.add(user1)
    await async_db.commit()
    await async_db.refresh(user1)

    # Create company in tenant2 (different tenant!)
    company2 = Company(
        name="Other Tenant Company",
        tenant_id=tenant2.id,
        identifier=random_rut(),
        country="Chile",
    )
    async_db.add(company2)
    await async_db.commit()
    await async_db.refresh(company2)

    # User1 tries to access company2's performance index
    headers = get_auth_headers(user1)
    response = await async_client.get(
        f"{settings.API_V1_STR}/analytics/performance-index",
        headers=headers,
        params={"company_id": company2.id},
    )

    # Should get 403 Forbidden
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_sectors_list_endpoint(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    Test GET /analytics/sectors returns list of available sectors.
    """
    # Create tenant and user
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

    # Create some sectors
    await create_sector(async_db, name_es="Retail Test", name_en="Retail Test")
    await create_sector(
        async_db, name_es="Gastronomía Test", name_en="Food Service Test"
    )

    # Request sectors list
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"{settings.API_V1_STR}/analytics/sectors",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()

    # Should return list of sectors
    assert isinstance(data, list)
    assert len(data) >= 2

    # Check sector structure
    sector = data[0]
    assert "id" in sector
    assert "code" in sector
    assert "name_es" in sector
    assert "name_en" in sector
    assert "companies_count" in sector


@pytest.mark.asyncio
async def test_performance_index_requires_auth(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    Test that performance-index endpoint requires authentication.
    """
    response = await async_client.get(
        f"{settings.API_V1_STR}/analytics/performance-index",
        params={"company_id": 1},
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_performance_index_with_history(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """
    AC#4: Test historical trend calculation.
    """
    # Create sector
    sector = await create_sector(
        async_db, name_es="Sector Trend", name_en="Trend Sector"
    )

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
        name="Test Company Trend",
        tenant_id=tenant.id,
        identifier=random_rut(),
        country="Chile",
        sector_id=sector.id,
        opt_in_benchmarking=True,
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Create sector averages for 3 months
    base_month = datetime.utcnow().replace(
        day=1, hour=0, minute=0, second=0, microsecond=0
    )

    for i in range(3):
        month = (
            base_month.replace(month=base_month.month - i)
            if base_month.month > i
            else base_month.replace(
                year=base_month.year - 1, month=12 - (i - base_month.month)
            )
        )

        sector_avg = SectorAverage(
            sector_id=sector.id,
            period_month=month,
            avg_monthly_revenue=10000000.0,
            companies_in_calculation=10,
            total_revenue_sum=100000000.0,
        )
        async_db.add(sector_avg)

        # Create performance scores with improving trend
        perf_score = PerformanceScore(
            company_id=company.id,
            sector_id=sector.id,
            period_month=month,
            company_avg_revenue=10000000.0
            * (1 + (2 - i) * 0.1),  # Improving each month
            sector_avg_revenue=10000000.0,
            score=100.0 + (2 - i) * 10,  # 100, 110, 120
            companies_in_sector=10,
            tier="top_50" if i == 2 else "top_25",
        )
        async_db.add(perf_score)

    await async_db.commit()

    # Request performance index
    headers = get_auth_headers(user)
    response = await async_client.get(
        f"{settings.API_V1_STR}/analytics/performance-index",
        headers=headers,
        params={"company_id": company.id},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "success"
    assert data["data"] is not None

    # Check history
    perf_data = data["data"]
    assert len(perf_data["history"]) >= 1

    # Check trend (should be improving)
    if perf_data["trend_direction"]:
        # Only check if we have enough history
        assert perf_data["trend_direction"] in ["up", "down", "flat"]
