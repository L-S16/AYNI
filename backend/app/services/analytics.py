"""
Analytics service for dashboard metrics and location breakdowns.

Story 3.6: Multi-Location Dashboard View Toggle
Handles dashboard data retrieval with location filtering support.

Story 5.1: Annual Dashboard Backend API
Implements get_annual_dashboard() with real queries against aggregates_monthly.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy import extract, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AggregateDaily, AggregateMonthly, Location, Transaction
from app.schemas.analytics import (
    AlertLevel,
    AnnualDashboardResponse,
    DailyDataPoint,
    DashboardMetrics,
    DashboardSummaryMetric,
    LocationMetrics,
    LocationMonthlyData,
    LocationSummary,
    MonthlyCardData,
    MonthlyComparison,
    MonthlyDashboardResponse,
    ProductPerformance,
)
from app.services.cache import DashboardCacheService
from app.services.location import get_company_for_tenant, get_location_for_company

logger = logging.getLogger("ayni.services.analytics")

# Spanish month names for Chilean locale (AC#6)
MONTH_NAMES_ES = {
    1: "Enero",
    2: "Febrero",
    3: "Marzo",
    4: "Abril",
    5: "Mayo",
    6: "Junio",
    7: "Julio",
    8: "Agosto",
    9: "Septiembre",
    10: "Octubre",
    11: "Noviembre",
    12: "Diciembre",
}

# Spanish day names (Story 5.3: Monthly Dashboard - AC#2)
DAY_NAMES_ES = {
    0: "Lunes",
    1: "Martes",
    2: "Miércoles",
    3: "Jueves",
    4: "Viernes",
    5: "Sábado",
    6: "Domingo",
}

# Cache TTL in seconds (1 hour = 3600) - AC#5
DASHBOARD_CACHE_TTL = 3600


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
    Uses real aggregate data from aggregates_monthly table (current year).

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

    # Get current year for aggregation
    current_year = datetime.now(timezone.utc).year

    # Query aggregated metrics per location for current year
    agg_query = (
        select(
            AggregateMonthly.location_id,
            func.sum(AggregateMonthly.revenue_sum).label("total_revenue"),
            func.sum(AggregateMonthly.transaction_count).label("total_transactions"),
        )
        .where(
            AggregateMonthly.company_id == company_id,
            extract("year", AggregateMonthly.period_start) == current_year,
        )
        .group_by(AggregateMonthly.location_id)
    )
    agg_result = await session.execute(agg_query)
    agg_data = {
        row.location_id: {
            "revenue": float(row.total_revenue) if row.total_revenue else 0.0,
            "transactions": int(row.total_transactions)
            if row.total_transactions
            else 0,
        }
        for row in agg_result.all()
    }

    # Query previous year data for growth calculation
    prev_year = current_year - 1
    prev_agg_query = (
        select(
            AggregateMonthly.location_id,
            func.sum(AggregateMonthly.revenue_sum).label("total_revenue"),
        )
        .where(
            AggregateMonthly.company_id == company_id,
            extract("year", AggregateMonthly.period_start) == prev_year,
        )
        .group_by(AggregateMonthly.location_id)
    )
    prev_result = await session.execute(prev_agg_query)
    prev_data = {
        row.location_id: float(row.total_revenue) if row.total_revenue else 0.0
        for row in prev_result.all()
    }

    # Build location metrics from real data
    breakdown = []
    for location in locations:
        loc_agg = agg_data.get(location.id, {"revenue": 0.0, "transactions": 0})
        revenue = loc_agg["revenue"]
        transactions = loc_agg["transactions"]

        # Calculate growth vs previous year
        prev_revenue = prev_data.get(location.id, 0.0)
        growth_pct = None
        if prev_revenue > 0:
            growth_pct = ((revenue - prev_revenue) / prev_revenue) * 100

        breakdown.append(
            LocationMetrics(
                id=location.id,
                name=location.name,
                is_primary=location.is_primary,
                revenue=revenue,
                transaction_count=transactions,
                avg_transaction=revenue / transactions if transactions > 0 else 0.0,
                growth_pct=round(growth_pct, 1) if growth_pct is not None else None,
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


# =============================================================================
# Story 5.1: Annual Dashboard Backend API
# =============================================================================


def _format_clp(value: float) -> str:
    """Format value as Chilean Peso currency string.

    Uses Chilean format: $X.XXX.XXX (periods as thousands separators).
    """
    # Round to integer for CLP (no decimals)
    rounded = int(round(value))
    # Format with periods as thousands separator
    formatted = f"{rounded:,}".replace(",", ".")
    return f"${formatted}"


def _calculate_alert_level(growth_pct: float | None) -> AlertLevel:
    """Calculate alert level based on growth percentage (AC#1).

    - success: growth_pct >= 0 (✅)
    - warning: -10 <= growth_pct < 0 (⚠️)
    - critical: growth_pct < -10 (❌)
    """
    if growth_pct is None:
        return AlertLevel.SUCCESS
    if growth_pct >= 0:
        return AlertLevel.SUCCESS
    elif growth_pct >= -10:
        return AlertLevel.WARNING
    else:
        return AlertLevel.CRITICAL


def _calculate_growth_direction(growth_pct: float | None) -> str | None:
    """Calculate growth direction string from percentage."""
    if growth_pct is None:
        return None
    if growth_pct > 0:
        return "up"
    elif growth_pct < 0:
        return "down"
    else:
        return "flat"


def _generate_cache_key(
    company_id: int, year: int, location_id: int | None = None
) -> str:
    """Generate cache key for dashboard data (AC#3, AC#5).

    Format: dashboard:{company_id}:annual:{year}:{location_id or 'all'}
    Uses centralized DashboardCacheService for consistency.
    """
    return DashboardCacheService.build_cache_key(
        company_id=company_id, view="annual", year=year, location_id=location_id
    )


async def _get_cached_dashboard(cache_key: str) -> dict | None:
    """Try to get cached dashboard data using centralized service."""
    return await DashboardCacheService.get(cache_key)


async def _set_cached_dashboard(cache_key: str, data: dict) -> None:
    """Store dashboard data in cache using centralized service."""
    await DashboardCacheService.set(cache_key, data)


async def get_annual_dashboard(
    session: AsyncSession,
    company_id: int,
    tenant_id: int,
    year: int,
    location_id: int | None = None,
    skip_cache: bool = False,
) -> tuple[AnnualDashboardResponse, bool]:
    """
    Get annual dashboard data with 12 monthly cards and summary metrics (AC#1-6).

    Queries aggregates_monthly table for real data, with Redis caching for
    performance (AC#5).

    Args:
        session: Database session with RLS context set
        company_id: ID of the company
        tenant_id: Tenant ID from current user
        year: Year to display (e.g., 2024)
        location_id: Optional location ID for filtered view (AC#3)
        skip_cache: If True, bypass cache and fetch fresh data

    Returns:
        Tuple of (AnnualDashboardResponse, cache_hit_bool)

    Raises:
        HTTPException: 404 if company or location not found
    """
    # Generate cache key (AC#3, AC#5)
    cache_key = _generate_cache_key(company_id, year, location_id)

    # Check cache first (AC#5)
    if not skip_cache:
        cached_data = await _get_cached_dashboard(cache_key)
        if cached_data:
            # Reconstruct response from cached dict
            return AnnualDashboardResponse(**cached_data), True

    # Cache miss - fetch from database
    logger.info(f"Cache miss: {cache_key} - querying database")

    # Verify company belongs to tenant and get company info
    company = await get_company_for_tenant(session, company_id, tenant_id)

    # If location_id provided, verify it belongs to company
    if location_id is not None:
        await get_location_for_company(session, location_id, tenant_id)

    # Query aggregates_monthly for the year (AC#1)
    # Single query with SUM/GROUP BY for performance (AC#5)
    base_query = select(
        extract("month", AggregateMonthly.period_start).label("month"),
        func.sum(AggregateMonthly.revenue_sum).label("revenue"),
        func.sum(AggregateMonthly.transaction_count).label("transactions"),
    ).where(
        AggregateMonthly.company_id == company_id,
        extract("year", AggregateMonthly.period_start) == year,
    )

    # Apply location filter if provided (AC#3)
    if location_id is not None:
        base_query = base_query.where(AggregateMonthly.location_id == location_id)

    base_query = base_query.group_by(
        extract("month", AggregateMonthly.period_start)
    ).order_by("month")

    result = await session.execute(base_query)
    monthly_data = {int(row.month): row for row in result.all()}

    # Build 12 monthly cards (AC#1, AC#4)
    months: list[MonthlyCardData] = []
    previous_revenue: float | None = None

    for month_num in range(1, 13):
        row = monthly_data.get(month_num)

        if row and row.revenue and row.revenue > 0:
            revenue = float(row.revenue)
            transactions = int(row.transactions)
            avg_transaction = revenue / transactions if transactions > 0 else 0.0
            has_data = True

            # Calculate growth vs previous month (AC#1)
            if previous_revenue is not None and previous_revenue > 0:
                growth_pct = ((revenue - previous_revenue) / previous_revenue) * 100
            else:
                growth_pct = None

            previous_revenue = revenue
        else:
            # Empty month (AC#4)
            revenue = 0.0
            transactions = 0
            avg_transaction = 0.0
            has_data = False
            growth_pct = None
            # Don't update previous_revenue for growth calculation

        months.append(
            MonthlyCardData(
                month=month_num,
                month_name=MONTH_NAMES_ES[month_num],
                revenue=revenue,
                revenue_formatted=_format_clp(revenue),
                transaction_count=transactions,
                avg_transaction=round(avg_transaction, 2),
                growth_pct=round(growth_pct, 2) if growth_pct is not None else None,
                growth_direction=_calculate_growth_direction(growth_pct),
                alert_level=_calculate_alert_level(growth_pct),
                has_data=has_data,
            )
        )

    # Calculate summary metrics (AC#2)
    months_with_data = [m for m in months if m.has_data]
    total_annual_revenue = sum(m.revenue for m in months)
    avg_monthly_revenue = (
        total_annual_revenue / len(months_with_data) if months_with_data else 0.0
    )

    # Get previous year's revenue for annual growth comparison (AC#2)
    prev_year_query = select(func.sum(AggregateMonthly.revenue_sum)).where(
        AggregateMonthly.company_id == company_id,
        extract("year", AggregateMonthly.period_start) == year - 1,
    )
    if location_id is not None:
        prev_year_query = prev_year_query.where(
            AggregateMonthly.location_id == location_id
        )
    prev_result = await session.execute(prev_year_query)
    prev_year_revenue = prev_result.scalar_one_or_none()

    # Calculate annual growth percentage
    annual_growth_pct = None
    if prev_year_revenue and prev_year_revenue > 0:
        annual_growth_pct = (
            (total_annual_revenue - prev_year_revenue) / prev_year_revenue
        ) * 100

    # Build summary metrics list (AC#2)
    summary: list[DashboardSummaryMetric] = [
        DashboardSummaryMetric(
            key="total_annual_revenue",
            label="Ingresos Anuales",
            value=total_annual_revenue,
            formatted=_format_clp(total_annual_revenue),
            change_pct=(
                round(annual_growth_pct, 2) if annual_growth_pct is not None else None
            ),
            change_direction=_calculate_growth_direction(annual_growth_pct),
            alert_level=_calculate_alert_level(annual_growth_pct),
            tooltip_key="tooltip_annual_revenue",
        ),
        DashboardSummaryMetric(
            key="annual_growth_pct",
            label="Crecimiento Anual",
            value=annual_growth_pct if annual_growth_pct is not None else 0.0,
            formatted=(
                f"{annual_growth_pct:+.1f}%"
                if annual_growth_pct is not None
                else "Sin datos previos"
            ),
            change_pct=None,  # This IS the change metric
            change_direction=None,
            alert_level=_calculate_alert_level(annual_growth_pct),
            tooltip_key="tooltip_annual_growth",
        ),
        DashboardSummaryMetric(
            key="avg_monthly_revenue",
            label="Promedio Mensual",
            value=avg_monthly_revenue,
            formatted=_format_clp(avg_monthly_revenue),
            change_pct=None,
            change_direction=None,
            alert_level=AlertLevel.SUCCESS,
            tooltip_key="tooltip_avg_monthly",
        ),
    ]

    # Get location breakdown if company-level view (AC#3)
    locations: list[LocationSummary] | None = None
    if location_id is None:
        # Fetch per-location annual totals in single query (AC#5)
        location_query = (
            select(
                AggregateMonthly.location_id,
                func.sum(AggregateMonthly.revenue_sum).label("revenue"),
            )
            .where(
                AggregateMonthly.company_id == company_id,
                extract("year", AggregateMonthly.period_start) == year,
            )
            .group_by(AggregateMonthly.location_id)
        )
        location_result = await session.execute(location_query)
        location_revenues = {
            row.location_id: float(row.revenue) for row in location_result.all()
        }

        # Get location details
        loc_details_result = await session.execute(
            select(Location).where(
                Location.company_id == company_id,
                Location.deleted_at.is_(None),
            )
        )
        location_objs = list(loc_details_result.scalars().all())

        if len(location_objs) >= 2:  # Only show breakdown for multi-location companies
            locations = []
            for loc in location_objs:
                loc_revenue = location_revenues.get(loc.id, 0.0)
                revenue_pct = (
                    (loc_revenue / total_annual_revenue * 100)
                    if total_annual_revenue > 0
                    else 0.0
                )
                locations.append(
                    LocationSummary(
                        id=loc.id,
                        name=loc.name,
                        is_primary=loc.is_primary,
                        revenue=loc_revenue,
                        revenue_pct=round(revenue_pct, 1),
                    )
                )
            # Sort by is_primary DESC, then revenue DESC
            locations.sort(key=lambda x: (not x.is_primary, -x.revenue))

    # Build response
    response = AnnualDashboardResponse(
        company_id=company_id,
        company_name=company.name,
        year=year,
        summary=summary,
        months=months,
        locations=locations,
        location_id=location_id,
        last_updated=datetime.now(timezone.utc),
        data_source="aggregates_monthly",
    )

    # Store in cache (AC#5)
    await _set_cached_dashboard(cache_key, response.model_dump())

    return response, False  # False = cache miss


# =============================================================================
# Story 5.3: Monthly Dashboard Backend API
# =============================================================================


def _generate_monthly_cache_key(
    company_id: int, year: int, month: int, location_id: int | None = None
) -> str:
    """Generate cache key for monthly dashboard data (AC#7).

    Format: dashboard:{company_id}:monthly:{year}:{month}:{location_id or 'all'}
    Uses centralized DashboardCacheService for consistency.
    """
    return DashboardCacheService.build_cache_key(
        company_id=company_id,
        view="monthly",
        year=year,
        month=month,
        location_id=location_id,
    )


async def get_monthly_dashboard(
    session: AsyncSession,
    company_id: int,
    tenant_id: int,
    year: int,
    month: int,
    location_id: int | None = None,
    skip_cache: bool = False,
) -> tuple[MonthlyDashboardResponse, bool]:
    """
    Get monthly dashboard data with daily data points and summary metrics (AC#1-8).

    Queries aggregates_daily table for daily data, with Redis caching for
    performance (AC#7).

    Args:
        session: Database session with RLS context set
        company_id: ID of the company
        tenant_id: Tenant ID from current user
        year: Year to display (e.g., 2025)
        month: Month number (1-12)
        location_id: Optional location ID for filtered view (AC#5)
        skip_cache: If True, bypass cache and fetch fresh data

    Returns:
        Tuple of (MonthlyDashboardResponse, cache_hit_bool)

    Raises:
        HTTPException: 404 if company or location not found
    """
    import calendar
    from datetime import date

    # Generate cache key (AC#7)
    cache_key = _generate_monthly_cache_key(company_id, year, month, location_id)

    # Check cache first (AC#7)
    if not skip_cache:
        cached_data = await _get_cached_dashboard(cache_key)
        if cached_data:
            # Reconstruct response from cached dict
            return MonthlyDashboardResponse(**cached_data), True

    # Cache miss - fetch from database
    logger.info(f"Cache miss: {cache_key} - querying database")

    # Verify company belongs to tenant and get company info
    company = await get_company_for_tenant(session, company_id, tenant_id)

    # If location_id provided, verify it belongs to company (AC#5)
    if location_id is not None:
        await get_location_for_company(session, location_id, tenant_id)

    # Get number of days in this month
    _, days_in_month = calendar.monthrange(year, month)

    # Query aggregates_daily for the month (AC#1, AC#2)
    base_query = select(
        AggregateDaily.period_start,
        AggregateDaily.revenue_sum,
        AggregateDaily.transaction_count,
        AggregateDaily.avg_transaction_value,
    ).where(
        AggregateDaily.company_id == company_id,
        extract("year", AggregateDaily.period_start) == year,
        extract("month", AggregateDaily.period_start) == month,
    )

    # Apply location filter if provided (AC#5)
    if location_id is not None:
        base_query = base_query.where(AggregateDaily.location_id == location_id)
    else:
        # Aggregate across all locations when no location_id specified
        base_query = (
            select(
                AggregateDaily.period_start,
                func.sum(AggregateDaily.revenue_sum).label("revenue_sum"),
                func.sum(AggregateDaily.transaction_count).label("transaction_count"),
            )
            .where(
                AggregateDaily.company_id == company_id,
                extract("year", AggregateDaily.period_start) == year,
                extract("month", AggregateDaily.period_start) == month,
            )
            .group_by(AggregateDaily.period_start)
        )

    base_query = base_query.order_by(AggregateDaily.period_start)

    result = await session.execute(base_query)
    daily_rows = {row.period_start.date(): row for row in result.all()}

    # Build daily data points (AC#2)
    daily_data: list[DailyDataPoint] = []
    previous_revenue: float | None = None
    total_monthly_revenue = 0.0
    total_monthly_transactions = 0

    for day in range(1, days_in_month + 1):
        current_date = date(year, month, day)
        row = daily_rows.get(current_date)

        if row and row.revenue_sum and row.revenue_sum > 0:
            revenue = float(row.revenue_sum)
            transactions = int(row.transaction_count)
            avg_ticket = revenue / transactions if transactions > 0 else 0.0
            has_data = True

            # Calculate growth vs previous day (AC#2)
            if previous_revenue is not None and previous_revenue > 0:
                vs_prev_day_pct = (
                    (revenue - previous_revenue) / previous_revenue
                ) * 100
            else:
                vs_prev_day_pct = None

            previous_revenue = revenue
            total_monthly_revenue += revenue
            total_monthly_transactions += transactions
        else:
            # Empty day (AC#8)
            revenue = 0.0
            transactions = 0
            avg_ticket = 0.0
            has_data = False
            vs_prev_day_pct = None
            # Don't update previous_revenue for growth calculation

        day_of_week = DAY_NAMES_ES[current_date.weekday()]

        daily_data.append(
            DailyDataPoint(
                date=current_date.isoformat(),
                day_of_week=day_of_week,
                revenue=revenue,
                revenue_formatted=_format_clp(revenue),
                transactions=transactions,
                avg_ticket=round(avg_ticket, 2),
                vs_prev_day_pct=(
                    round(vs_prev_day_pct, 2) if vs_prev_day_pct is not None else None
                ),
                alert_level=_calculate_alert_level(vs_prev_day_pct),
                has_data=has_data,
            )
        )

    # Get top products (AC#3) - from transactions table
    # Note: Transaction model has product_id (string), not product_name
    top_products: list[ProductPerformance] = []
    products_query = select(
        Transaction.product_id,
        func.sum(Transaction.quantity).label("quantity_sold"),
        func.sum(Transaction.price_total).label("revenue"),
    ).where(
        Transaction.company_id == company_id,
        extract("year", Transaction.transaction_dt) == year,
        extract("month", Transaction.transaction_dt) == month,
    )

    if location_id is not None:
        products_query = products_query.where(Transaction.location_id == location_id)

    products_query = (
        products_query.group_by(Transaction.product_id)
        .order_by(func.sum(Transaction.price_total).desc())
        .limit(10)
    )

    products_result = await session.execute(products_query)
    product_rows = products_result.all()

    for rank, prod_row in enumerate(product_rows, start=1):
        prod_revenue = float(prod_row.revenue) if prod_row.revenue else 0.0
        revenue_pct = (
            (prod_revenue / total_monthly_revenue * 100)
            if total_monthly_revenue > 0
            else 0.0
        )
        top_products.append(
            ProductPerformance(
                rank=rank,
                # product_id is used as product name (display string from CSV)
                product_name=prod_row.product_id or "Sin nombre",
                quantity_sold=int(prod_row.quantity_sold)
                if prod_row.quantity_sold
                else 0,
                revenue=prod_revenue,
                revenue_formatted=_format_clp(prod_revenue),
                revenue_pct=round(revenue_pct, 2),
            )
        )

    # Get previous month's revenue for growth calculation
    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1

    prev_month_query = select(func.sum(AggregateDaily.revenue_sum)).where(
        AggregateDaily.company_id == company_id,
        extract("year", AggregateDaily.period_start) == prev_year,
        extract("month", AggregateDaily.period_start) == prev_month,
    )
    if location_id is not None:
        prev_month_query = prev_month_query.where(
            AggregateDaily.location_id == location_id
        )
    prev_month_result = await session.execute(prev_month_query)
    prev_month_revenue = prev_month_result.scalar_one_or_none()

    # Calculate monthly growth percentage
    monthly_growth_pct = None
    if prev_month_revenue and prev_month_revenue > 0:
        monthly_growth_pct = (
            (total_monthly_revenue - prev_month_revenue) / prev_month_revenue
        ) * 100

    # Get year-over-year comparison (AC#6)
    vs_last_year: MonthlyComparison | None = None
    prev_year_same_month_query = select(func.sum(AggregateDaily.revenue_sum)).where(
        AggregateDaily.company_id == company_id,
        extract("year", AggregateDaily.period_start) == year - 1,
        extract("month", AggregateDaily.period_start) == month,
    )
    if location_id is not None:
        prev_year_same_month_query = prev_year_same_month_query.where(
            AggregateDaily.location_id == location_id
        )
    prev_year_result = await session.execute(prev_year_same_month_query)
    prev_year_revenue = prev_year_result.scalar_one_or_none()

    if prev_year_revenue and prev_year_revenue > 0:
        yoy_change_pct = (
            (total_monthly_revenue - prev_year_revenue) / prev_year_revenue
        ) * 100
        vs_last_year = MonthlyComparison(
            previous_year_revenue=float(prev_year_revenue),
            previous_year_formatted=_format_clp(prev_year_revenue),
            change_pct=round(yoy_change_pct, 2),
            change_direction=_calculate_growth_direction(yoy_change_pct) or "flat",
        )

    # Build summary metrics (AC#1)
    avg_ticket_overall = (
        total_monthly_revenue / total_monthly_transactions
        if total_monthly_transactions > 0
        else 0.0
    )

    summary: list[DashboardSummaryMetric] = [
        DashboardSummaryMetric(
            key="total_monthly_revenue",
            label="Ingresos del Mes",
            value=total_monthly_revenue,
            formatted=_format_clp(total_monthly_revenue),
            change_pct=(
                round(monthly_growth_pct, 2) if monthly_growth_pct is not None else None
            ),
            change_direction=_calculate_growth_direction(monthly_growth_pct),
            alert_level=_calculate_alert_level(monthly_growth_pct),
            tooltip_key="tooltip_monthly_revenue",
        ),
        DashboardSummaryMetric(
            key="monthly_growth_pct",
            label="Crecimiento Mensual",
            value=monthly_growth_pct if monthly_growth_pct is not None else 0.0,
            formatted=(
                f"{monthly_growth_pct:+.1f}%"
                if monthly_growth_pct is not None
                else "Sin datos previos"
            ),
            change_pct=None,  # This IS the change metric
            change_direction=None,
            alert_level=_calculate_alert_level(monthly_growth_pct),
            tooltip_key="tooltip_monthly_growth",
        ),
        DashboardSummaryMetric(
            key="avg_ticket",
            label="Ticket Promedio",
            value=avg_ticket_overall,
            formatted=_format_clp(avg_ticket_overall),
            change_pct=None,
            change_direction=None,
            alert_level=AlertLevel.SUCCESS,
            tooltip_key="tooltip_avg_ticket",
        ),
    ]

    # Get location comparison if company-level view (AC#4)
    location_comparison: list[LocationMonthlyData] | None = None
    if location_id is None:
        # Fetch per-location monthly totals in single query
        location_query = (
            select(
                AggregateDaily.location_id,
                func.sum(AggregateDaily.revenue_sum).label("revenue"),
                func.sum(AggregateDaily.transaction_count).label("transactions"),
            )
            .where(
                AggregateDaily.company_id == company_id,
                extract("year", AggregateDaily.period_start) == year,
                extract("month", AggregateDaily.period_start) == month,
            )
            .group_by(AggregateDaily.location_id)
        )
        location_result = await session.execute(location_query)
        location_data = {
            row.location_id: {
                "revenue": float(row.revenue),
                "transactions": int(row.transactions),
            }
            for row in location_result.all()
        }

        # Get location details
        loc_details_result = await session.execute(
            select(Location).where(
                Location.company_id == company_id,
                Location.deleted_at.is_(None),
            )
        )
        location_objs = list(loc_details_result.scalars().all())

        if len(location_objs) >= 2:  # Only show breakdown for multi-location companies
            # Get previous month data for growth calculation
            prev_location_query = (
                select(
                    AggregateDaily.location_id,
                    func.sum(AggregateDaily.revenue_sum).label("revenue"),
                )
                .where(
                    AggregateDaily.company_id == company_id,
                    extract("year", AggregateDaily.period_start) == prev_year,
                    extract("month", AggregateDaily.period_start) == prev_month,
                )
                .group_by(AggregateDaily.location_id)
            )
            prev_loc_result = await session.execute(prev_location_query)
            prev_loc_data = {
                row.location_id: float(row.revenue) for row in prev_loc_result.all()
            }

            # Collect raw location data for sorting before creating objects
            raw_location_data = []
            for loc in location_objs:
                loc_data = location_data.get(
                    loc.id, {"revenue": 0.0, "transactions": 0}
                )
                loc_revenue = loc_data["revenue"]
                loc_transactions = loc_data["transactions"]

                # Calculate growth vs previous month
                prev_loc_revenue = prev_loc_data.get(loc.id, 0.0)
                loc_growth_pct = None
                if prev_loc_revenue > 0:
                    loc_growth_pct = (
                        (loc_revenue - prev_loc_revenue) / prev_loc_revenue
                    ) * 100

                raw_location_data.append(
                    {
                        "location_id": loc.id,
                        "name": loc.name,
                        "revenue": loc_revenue,
                        "transactions": loc_transactions,
                        "growth_pct": loc_growth_pct,
                    }
                )

            # Sort by revenue DESC before creating objects
            raw_location_data.sort(key=lambda x: -x["revenue"])

            # Create objects with proper ranks (1-indexed)
            location_comparison = [
                LocationMonthlyData(
                    location_id=item["location_id"],
                    name=item["name"],
                    revenue=item["revenue"],
                    revenue_formatted=_format_clp(item["revenue"]),
                    transactions=item["transactions"],
                    growth_pct=(
                        round(item["growth_pct"], 2)
                        if item["growth_pct"] is not None
                        else None
                    ),
                    rank=rank,
                )
                for rank, item in enumerate(raw_location_data, start=1)
            ]

    # Build response
    response = MonthlyDashboardResponse(
        company_id=company_id,
        company_name=company.name,
        year=year,
        month=month,
        month_name=MONTH_NAMES_ES[month],
        summary=summary,
        daily_data=daily_data,
        top_products=top_products,
        location_comparison=location_comparison,
        vs_last_year=vs_last_year,
        location_id=location_id,
        last_updated=datetime.now(timezone.utc),
        data_source="aggregates_daily",
    )

    # Store in cache (AC#7)
    await _set_cached_dashboard(cache_key, response.model_dump())

    return response, False  # False = cache miss
