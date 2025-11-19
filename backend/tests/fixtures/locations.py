"""
Location test fixtures for Epic 3.

Provides pytest-asyncio fixtures for creating test locations with:
- Proper async/await patterns
- Automatic cleanup via transaction rollback
- Integration with test companies
- Multi-location scenarios
"""
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Company, Location


@pytest_asyncio.fixture
async def test_location(test_company: Company, async_db: AsyncSession) -> Location:
    """
    Create a test location with cleanup.

    Depends on test_company fixture to ensure a company exists.

    Args:
        test_company: Company fixture from companies.py
        async_db: Async database session

    Returns:
        Location: Test location for the test company
    """
    location = Location(
        company_id=test_company.id,
        name="Test Store #1",
        address="123 Test St, Santiago, Chile",
        website=None,
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    yield location

    # Cleanup handled by transaction rollback


@pytest_asyncio.fixture
async def test_location_web_based(
    test_company: Company, async_db: AsyncSession
) -> Location:
    """
    Create a web-based test location (no physical address).

    Args:
        test_company: Company fixture
        async_db: Async database session

    Returns:
        Location: Web-based location with website only
    """
    location = Location(
        company_id=test_company.id,
        name="Online Store",
        address=None,  # Web-based, no physical address
        website="https://test-store.example.com",
        is_primary=False,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    yield location

    # Cleanup handled by transaction rollback


@pytest_asyncio.fixture
async def multi_location_company(
    test_company: Company, async_db: AsyncSession
) -> tuple[Company, list[Location]]:
    """
    Create a company with multiple locations for multi-location testing.

    Args:
        test_company: Company fixture
        async_db: Async database session

    Returns:
        tuple[Company, list[Location]]: Company and list of 4 locations
    """
    locations = [
        Location(
            company_id=test_company.id,
            name="Casa Matriz",
            address="Av. Providencia 123, Santiago, Chile",
            is_primary=True,
        ),
        Location(
            company_id=test_company.id,
            name="Sucursal Las Condes",
            address="Av. Apoquindo 456, Las Condes, Chile",
            is_primary=False,
        ),
        Location(
            company_id=test_company.id,
            name="Sucursal Viña del Mar",
            address="Calle Marina 789, Viña del Mar, Chile",
            is_primary=False,
        ),
        Location(
            company_id=test_company.id,
            name="Tienda Online",
            website="https://tienda.example.cl",
            is_primary=False,
        ),
    ]

    for location in locations:
        async_db.add(location)

    await async_db.commit()

    # Refresh all locations
    for location in locations:
        await async_db.refresh(location)

    yield test_company, locations

    # Cleanup handled by transaction rollback


@pytest_asyncio.fixture
async def primary_and_secondary_locations(
    test_company: Company, async_db: AsyncSession
) -> tuple[Location, Location]:
    """
    Create primary and secondary locations for testing location hierarchy.

    Args:
        test_company: Company fixture
        async_db: Async database session

    Returns:
        tuple[Location, Location]: Primary location and secondary location
    """
    primary = Location(
        company_id=test_company.id,
        name="Main Store",
        address="Main St 100, Santiago, Chile",
        is_primary=True,
    )
    async_db.add(primary)

    secondary = Location(
        company_id=test_company.id,
        name="Branch Store",
        address="Branch St 200, Santiago, Chile",
        is_primary=False,
    )
    async_db.add(secondary)

    await async_db.commit()
    await async_db.refresh(primary)
    await async_db.refresh(secondary)

    yield primary, secondary

    # Cleanup handled by transaction rollback


@pytest_asyncio.fixture
async def location_with_soft_delete(
    test_company: Company, async_db: AsyncSession
) -> Location:
    """
    Create a soft-deleted location for testing deletion flows.

    Args:
        test_company: Company fixture
        async_db: Async database session

    Returns:
        Location: Soft-deleted test location
    """
    from datetime import datetime

    location = Location(
        company_id=test_company.id,
        name="Deleted Store",
        address="Old Address 999, Santiago, Chile",
        is_primary=False,
        deleted_at=datetime.utcnow(),  # Mark as deleted
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    yield location

    # Cleanup handled by transaction rollback
