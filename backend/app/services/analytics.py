"""
Analytics service for dashboard metrics and location breakdowns.

Story 3.6: Multi-Location Dashboard View Toggle
Handles dashboard data retrieval with location filtering support.
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Location
from app.schemas.analytics import DashboardMetrics, LocationMetrics
from app.services.location import get_company_for_tenant, get_location_for_company


async def get_dashboard_metrics(
    session: AsyncSession,
    company_id: int,
    tenant_id: int,
    location_id: int | None = None,
) -> DashboardMetrics:
    """
    Get dashboard metrics for company or specific location (AC#1, AC#2).

    This is a stub implementation that returns mock data until Epic 5
    implements real analytics aggregation.

    Args:
        session: Database session with RLS context set
        company_id: ID of the company
        tenant_id: Tenant ID from current user
        location_id: Optional location ID for filtered view

    Returns:
        Dashboard metrics (revenue, transaction count, avg transaction, growth)

    Raises:
        HTTPException: 404 if company or location not found
    """
    # Verify company belongs to tenant
    await get_company_for_tenant(session, company_id, tenant_id)

    # If location_id provided, verify it belongs to company
    if location_id is not None:
        await get_location_for_company(session, location_id, tenant_id)

    # TODO (Epic 5): Replace with real analytics aggregation from transactions
    # For now, return mock data
    base_revenue = 5000000.0 if location_id is None else 1500000.0
    base_transactions = 1500 if location_id is None else 450

    return DashboardMetrics(
        revenue=base_revenue,
        transaction_count=base_transactions,
        avg_transaction=base_revenue / base_transactions,
        growth_pct=12.5 if location_id is None else 10.0,
    )


async def get_location_breakdown(
    session: AsyncSession, company_id: int, tenant_id: int
) -> list[LocationMetrics]:
    """
    Get metrics summary for each location in a company (AC#1, AC#6).

    Returns location metrics sorted by is_primary DESC, then revenue DESC.

    Args:
        session: Database session with RLS context set
        company_id: ID of the company
        tenant_id: Tenant ID from current user

    Returns:
        List of location metrics with revenue, transaction count, avg transaction

    Raises:
        HTTPException: 404 if company not found
    """
    # Verify company belongs to tenant
    await get_company_for_tenant(session, company_id, tenant_id)

    # Get all locations for company
    result = await session.execute(
        select(Location)
        .where(
            Location.company_id == company_id,
            Location.deleted_at.is_(None),
        )
        .order_by(Location.is_primary.desc(), Location.created_at.asc())
    )
    locations = list(result.scalars().all())

    # TODO (Epic 5): Replace with real analytics aggregation
    # For now, generate mock metrics based on location position
    breakdown = []
    for idx, location in enumerate(locations):
        # Generate mock data with some variance
        base_revenue = 2500000.0 if idx == 0 else 1500000.0 - (idx * 500000.0)
        base_transactions = 750 if idx == 0 else 450 - (idx * 150)

        # Ensure positive values
        base_revenue = max(base_revenue, 500000.0)
        base_transactions = max(base_transactions, 100)

        breakdown.append(
            LocationMetrics(
                id=location.id,
                name=location.name,
                is_primary=location.is_primary,
                revenue=base_revenue,
                transaction_count=base_transactions,
                avg_transaction=base_revenue / base_transactions,
                growth_pct=15.0 if location.is_primary else 10.0 - (idx * 2.0),
            )
        )

    # Sort by is_primary DESC, then revenue DESC (secondary sort)
    breakdown.sort(key=lambda x: (not x.is_primary, -x.revenue))

    return breakdown


async def count_locations(
    session: AsyncSession, company_id: int, tenant_id: int
) -> int:
    """
    Count total locations for a company.

    Args:
        session: Database session with RLS context set
        company_id: ID of the company
        tenant_id: Tenant ID from current user

    Returns:
        Number of locations for the company

    Raises:
        HTTPException: 404 if company not found
    """
    # Verify company belongs to tenant
    await get_company_for_tenant(session, company_id, tenant_id)

    result = await session.execute(
        select(func.count())
        .select_from(Location)
        .where(
            Location.company_id == company_id,
            Location.deleted_at.is_(None),
        )
    )
    return result.scalar_one()
