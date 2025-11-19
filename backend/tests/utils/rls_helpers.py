"""
RLS (Row Level Security) test utilities for Epic 3.

Provides helper functions for testing tenant isolation and RLS policies:
- Set RLS context for testing
- Verify tenant isolation between companies
- Test RLS policy enforcement
- Validate cross-tenant data access prevention
"""
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Company, Location


async def set_rls_context(session: AsyncSession, tenant_id: int) -> None:
    """
    Set RLS (Row Level Security) context for testing tenant isolation.

    This function sets the PostgreSQL session variable that RLS policies
    use to filter data by tenant_id.

    Args:
        session: Async database session
        tenant_id: The tenant ID to set as current context

    Example:
        >>> await set_rls_context(session, tenant_id=123)
        >>> # All subsequent queries will be filtered to tenant_id=123
    """
    await session.execute(
        text("SET app.current_tenant = :tenant_id"), {"tenant_id": str(tenant_id)}
    )


async def clear_rls_context(session: AsyncSession) -> None:
    """
    Clear RLS context (unset the tenant filter).

    Useful for test cleanup or when you need to query across all tenants.

    Args:
        session: Async database session

    Example:
        >>> await clear_rls_context(session)
        >>> # Queries will no longer be filtered by tenant_id
    """
    await session.execute(text("RESET app.current_tenant"))


async def get_current_rls_context(session: AsyncSession) -> int | None:
    """
    Get the current RLS tenant context.

    Returns:
        int | None: Current tenant ID or None if not set

    Example:
        >>> tenant_id = await get_current_rls_context(session)
        >>> assert tenant_id == 123
    """
    result = await session.execute(
        text("SELECT current_setting('app.current_tenant', true)")
    )
    value = result.scalar()
    return int(value) if value and value != "" else None


async def verify_tenant_isolation(
    session: AsyncSession, tenant_id: int, other_tenant_id: int
) -> dict[str, bool]:
    """
    Verify data isolation between two tenants.

    Tests that:
    1. When RLS context is set to tenant_id, only that tenant's data is visible
    2. Other tenant's data cannot be accessed
    3. Cross-tenant queries return empty results

    Args:
        session: Async database session
        tenant_id: The tenant that should be able to see their data
        other_tenant_id: The tenant whose data should NOT be visible

    Returns:
        dict with test results:
        {
            "can_see_own_data": bool,
            "cannot_see_other_data": bool,
            "isolation_working": bool
        }

    Example:
        >>> results = await verify_tenant_isolation(session, tenant_id=1, other_tenant_id=2)
        >>> assert results["isolation_working"]
    """
    from sqlalchemy import func, select

    # Set RLS context to first tenant
    await set_rls_context(session, tenant_id)

    # Check if we can see our own tenant's companies
    result = await session.execute(
        select(func.count(Company.id)).where(Company.tenant_id == tenant_id)
    )
    own_companies_count = result.scalar()

    # Check if we can see other tenant's companies (should be 0 with RLS)
    result = await session.execute(
        select(func.count(Company.id)).where(Company.tenant_id == other_tenant_id)
    )
    other_companies_count = result.scalar()

    # Clear context
    await clear_rls_context(session)

    return {
        "can_see_own_data": own_companies_count > 0,
        "cannot_see_other_data": other_companies_count == 0,
        "isolation_working": own_companies_count > 0 and other_companies_count == 0,
    }


async def test_rls_policy_on_companies(session: AsyncSession, tenant_id: int) -> bool:
    """
    Test that RLS policy is correctly applied to companies table.

    Args:
        session: Async database session
        tenant_id: Tenant ID to test with

    Returns:
        bool: True if RLS policy is working correctly

    Example:
        >>> assert await test_rls_policy_on_companies(session, tenant_id=123)
    """
    from sqlalchemy import select

    # Set RLS context
    await set_rls_context(session, tenant_id)

    # Query all companies (should only return companies for this tenant)
    result = await session.execute(select(Company))
    companies = result.scalars().all()

    # Verify all returned companies belong to the current tenant
    all_match_tenant = all(c.tenant_id == tenant_id for c in companies)

    # Clear context
    await clear_rls_context(session)

    return all_match_tenant


async def test_rls_policy_on_locations(session: AsyncSession, tenant_id: int) -> bool:
    """
    Test that RLS policy is correctly applied to locations table.

    Locations should be filtered by the company's tenant_id through the
    foreign key relationship.

    Args:
        session: Async database session
        tenant_id: Tenant ID to test with

    Returns:
        bool: True if RLS policy is working correctly

    Example:
        >>> assert await test_rls_policy_on_locations(session, tenant_id=123)
    """
    from sqlalchemy import select

    # Set RLS context
    await set_rls_context(session, tenant_id)

    # Query all locations (should only return locations for companies in this tenant)
    result = await session.execute(
        select(Location).join(Company, Location.company_id == Company.id)
    )
    locations = result.scalars().all()

    # Verify all returned locations belong to companies in the current tenant
    result = await session.execute(
        select(Company.id).where(Company.tenant_id == tenant_id)
    )
    tenant_company_ids = [row[0] for row in result.all()]

    all_match_tenant = all(loc.company_id in tenant_company_ids for loc in locations)

    # Clear context
    await clear_rls_context(session)

    return all_match_tenant


async def test_cross_tenant_data_isolation(
    session: AsyncSession, tenant1_id: int, tenant2_id: int
) -> dict[str, bool]:
    """
    Comprehensive test of cross-tenant data isolation.

    Tests:
    1. Tenant 1 can only see their own companies
    2. Tenant 2 can only see their own companies
    3. No data leakage between tenants
    4. RLS policies enforce isolation at database level

    Args:
        session: Async database session
        tenant1_id: First tenant ID
        tenant2_id: Second tenant ID

    Returns:
        dict with detailed test results

    Example:
        >>> results = await test_cross_tenant_data_isolation(session, 1, 2)
        >>> assert results["isolation_complete"]
    """
    from sqlalchemy import func, select

    # Test tenant 1 isolation
    await set_rls_context(session, tenant1_id)
    result = await session.execute(
        select(func.count(Company.id)).where(Company.tenant_id == tenant1_id)
    )
    tenant1_can_see_own = result.scalar() > 0

    result = await session.execute(
        select(func.count(Company.id)).where(Company.tenant_id == tenant2_id)
    )
    tenant1_cannot_see_tenant2 = result.scalar() == 0

    # Test tenant 2 isolation
    await set_rls_context(session, tenant2_id)
    result = await session.execute(
        select(func.count(Company.id)).where(Company.tenant_id == tenant2_id)
    )
    tenant2_can_see_own = result.scalar() > 0

    result = await session.execute(
        select(func.count(Company.id)).where(Company.tenant_id == tenant1_id)
    )
    tenant2_cannot_see_tenant1 = result.scalar() == 0

    # Clear context
    await clear_rls_context(session)

    return {
        "tenant1_can_see_own": tenant1_can_see_own,
        "tenant1_cannot_see_tenant2": tenant1_cannot_see_tenant2,
        "tenant2_can_see_own": tenant2_can_see_own,
        "tenant2_cannot_see_tenant1": tenant2_cannot_see_tenant1,
        "isolation_complete": all(
            [
                tenant1_can_see_own,
                tenant1_cannot_see_tenant2,
                tenant2_can_see_own,
                tenant2_cannot_see_tenant1,
            ]
        ),
    }


async def test_company_switcher_updates_rls_context(
    session: AsyncSession, old_tenant_id: int, new_tenant_id: int
) -> bool:
    """
    Test that switching companies updates the RLS context correctly.

    Simulates a user switching from one company to another and verifies
    that the RLS context is updated accordingly.

    Args:
        session: Async database session
        old_tenant_id: Original tenant ID
        new_tenant_id: New tenant ID after switch

    Returns:
        bool: True if context switching works correctly

    Example:
        >>> assert await test_company_switcher_updates_rls_context(session, 1, 2)
    """
    # Set initial context
    await set_rls_context(session, old_tenant_id)

    # Verify initial context
    current = await get_current_rls_context(session)
    if current != old_tenant_id:
        return False

    # Switch context (simulating company switcher)
    await set_rls_context(session, new_tenant_id)

    # Verify new context
    current = await get_current_rls_context(session)
    if current != new_tenant_id:
        return False

    # Clear context
    await clear_rls_context(session)

    return True
