"""
Company test fixtures for Epic 3.

Provides pytest-asyncio fixtures for creating test companies with:
- Proper async/await patterns
- Automatic cleanup via transaction rollback
- Test RUT identifiers
- Integration with test users and tenants
"""
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Company, Tenant, User


@pytest_asyncio.fixture
async def test_company(async_db: AsyncSession) -> Company:
    """
    Create a test company with cleanup.

    The company is created within a transaction that will be rolled back
    after the test completes, ensuring no database pollution.

    Returns:
        Company: Test company with name "Test Company ABC" and test RUT
    """
    from sqlalchemy import select

    # Get or create a test tenant
    result = await async_db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one_or_none()
    if not tenant:
        tenant = Tenant()
        async_db.add(tenant)
        await async_db.commit()
        await async_db.refresh(tenant)

    # Create test company
    company = Company(
        tenant_id=tenant.id,
        name="Test Company ABC",
        identifier="11.111.111-1",  # Test RUT (Chilean tax ID)
        country="Chile",
        industry="Retail",
        timezone="America/Santiago",
        opt_in_benchmarking=True,
        is_demo=False,
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    yield company

    # Cleanup handled by transaction rollback in conftest.py


@pytest_asyncio.fixture
async def test_company_with_user(async_db: AsyncSession) -> tuple[Company, User]:
    """
    Create a test company with an associated test user.

    Returns:
        tuple[Company, User]: Test company and its owner user
    """
    from sqlalchemy import select

    from app.core.security import get_password_hash

    # Get or create a test tenant
    result = await async_db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one_or_none()
    if not tenant:
        tenant = Tenant()
        async_db.add(tenant)
        await async_db.commit()
        await async_db.refresh(tenant)

    # Create test user
    user = User(
        email="testcompanyowner@example.com",
        hashed_password=get_password_hash("testpassword123"),
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    # Create test company
    company = Company(
        tenant_id=tenant.id,
        name="Test Company with Owner",
        identifier="99.999.999-9",  # Test RUT
        country="Chile",
        industry="Restaurant",
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    yield company, user

    # Cleanup handled by transaction rollback


@pytest_asyncio.fixture
async def multi_company_tenant(async_db: AsyncSession) -> tuple[Tenant, list[Company]]:
    """
    Create a tenant with multiple companies for multi-company testing.

    Returns:
        tuple[Tenant, list[Company]]: Tenant and list of 3 test companies
    """
    # Create test tenant
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    # Create multiple companies for the same tenant
    companies = [
        Company(
            tenant_id=tenant.id,
            name=f"Test Company {i+1}",
            identifier=f"11.111.11{i}-1",  # Different test RUTs
            country="Chile",
            industry="Retail" if i % 2 == 0 else "Restaurant",
        )
        for i in range(3)
    ]

    for company in companies:
        async_db.add(company)

    await async_db.commit()

    # Refresh all companies
    for company in companies:
        await async_db.refresh(company)

    yield tenant, companies

    # Cleanup handled by transaction rollback


@pytest_asyncio.fixture
async def demo_company(async_db: AsyncSession) -> Company:
    """
    Create a demo company for playground testing.

    Returns:
        Company: Demo company marked with is_demo=True
    """
    from sqlalchemy import select

    # Get or create a test tenant
    result = await async_db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one_or_none()
    if not tenant:
        tenant = Tenant()
        async_db.add(tenant)
        await async_db.commit()
        await async_db.refresh(tenant)

    # Create demo company
    company = Company(
        tenant_id=tenant.id,
        name="Demo Company - Playground",
        identifier="12.345.678-5",  # Test RUT
        country="Chile",
        industry="Demo",
        is_demo=True,  # Mark as demo
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    yield company

    # Cleanup handled by transaction rollback
