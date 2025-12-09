"""
Analytics endpoints for dashboard data.

Story 3.6: Multi-Location Dashboard View Toggle
Provides dashboard metrics with location filtering support.

Story 5.1: Annual Dashboard Backend API
Adds view/year parameters for annual dashboard with real aggregates data.

Story 5.3: Monthly Dashboard Backend API
Adds monthly drill-down with daily data points and top products.
"""

import logging
from datetime import datetime

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models import User
from app.schemas.analytics import (
    AnnualDashboardApiResponse,
    DashboardData,
    DashboardResponse,
    MonthlyDashboardApiResponse,
)
from app.services import analytics as analytics_service

logger = logging.getLogger("ayni.api.analytics")
router = APIRouter()


@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(
    company_id: int = Query(..., description="Company ID"),
    location_id: int | None = Query(
        default=None, description="Optional location ID for filtered view"
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DashboardResponse:
    """
    Get dashboard metrics for company or specific location (AC#1, AC#2, AC#4).

    **Company-Level View** (no location_id):
    - Returns aggregated metrics across all locations
    - Includes location_breakdown array with per-location metrics
    - Used for overview dashboard

    **Location-Level View** (with location_id):
    - Returns metrics filtered to specific location
    - location_breakdown is null (not needed for single location)
    - Used for drill-down view

    **Single-Location Companies** (AC#3):
    - Returns location_breakdown as null (simplified UI)

    Args:
        company_id: ID of the company
        location_id: Optional location ID for filtered view
        current_user: Authenticated user (from JWT)
        db: Database session

    Returns:
        Dashboard data with metrics and optional location breakdown

    Raises:
        HTTPException: 404 if company or location not found
        HTTPException: 403 if user doesn't have access to company
    """
    logger.info(
        "Dashboard request",
        extra={
            "company_id": company_id,
            "location_id": location_id,
            "user_id": str(current_user.id),
        },
    )

    # Get location count for UI decisions (AC#3)
    location_count = await analytics_service.count_locations(
        db, company_id, current_user.tenant_id
    )

    # Get main metrics (company-level or location-specific)
    metrics = await analytics_service.get_dashboard_metrics(
        db, company_id, current_user.tenant_id, location_id
    )

    # Get location breakdown (only for company-level view with 2+ locations)
    location_breakdown = None
    location_name = None

    if location_id is None:
        # Company-level view: include breakdown if 2+ locations
        if location_count >= 2:
            location_breakdown = await analytics_service.get_location_breakdown(
                db, company_id, current_user.tenant_id
            )
    else:
        # Location-level view: get location name for breadcrumb
        from app.services.location import get_location_for_company

        location = await get_location_for_company(
            db, location_id, current_user.tenant_id
        )
        location_name = location.name

    dashboard_data = DashboardData(
        company_id=company_id,
        location_id=location_id,
        location_count=location_count,
        location_name=location_name,
        metrics=metrics,
        location_breakdown=location_breakdown,
    )

    return DashboardResponse(status="success", data=dashboard_data)


# =============================================================================
# Story 5.1: Annual Dashboard Backend API
# =============================================================================


@router.get("/dashboard/annual", response_model=AnnualDashboardApiResponse)
async def get_annual_dashboard(
    response: Response,
    company_id: int = Query(..., description="Company ID"),
    year: int = Query(
        default=None,
        description="Year for dashboard data (defaults to current year)",
    ),
    location_id: int | None = Query(
        default=None, description="Optional location ID for filtered view (AC#3)"
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AnnualDashboardApiResponse:
    """
    Get annual dashboard with 12 monthly cards and summary metrics (AC#1-6).

    **Annual View** (view=annual):
    - Returns 12 monthly cards with revenue, transactions, growth
    - Includes 3 summary metrics: total revenue, annual growth, avg monthly
    - Optional location breakdown for multi-location companies

    **Caching** (AC#5):
    - Cache hit: <50ms response
    - Cache miss: <500ms response
    - X-Cache header indicates HIT or MISS

    **Location Filtering** (AC#3):
    - Add location_id to filter to specific location
    - Cache key includes location_id for tenant isolation

    Args:
        company_id: ID of the company
        year: Year for data (defaults to current year)
        location_id: Optional location ID for filtered view
        current_user: Authenticated user (from JWT)
        db: Database session

    Returns:
        Annual dashboard data with monthly cards and summary metrics

    Raises:
        HTTPException: 404 if company or location not found
        HTTPException: 403 if user doesn't have access to company
    """
    # Default to current year if not provided
    if year is None:
        year = datetime.now().year

    logger.info(
        "Annual dashboard request",
        extra={
            "company_id": company_id,
            "year": year,
            "location_id": location_id,
            "user_id": str(current_user.id),
        },
    )

    # Get annual dashboard data with caching (AC#1-6)
    dashboard_data, cache_hit = await analytics_service.get_annual_dashboard(
        session=db,
        company_id=company_id,
        tenant_id=current_user.tenant_id,
        year=year,
        location_id=location_id,
    )

    # Set X-Cache header (AC#5)
    response.headers["X-Cache"] = "HIT" if cache_hit else "MISS"

    return AnnualDashboardApiResponse(status="success", data=dashboard_data)


# =============================================================================
# Story 5.3: Monthly Dashboard Backend API
# =============================================================================


@router.get("/dashboard/monthly", response_model=MonthlyDashboardApiResponse)
async def get_monthly_dashboard(
    response: Response,
    company_id: int = Query(..., description="Company ID"),
    year: int = Query(
        default=None,
        description="Year for dashboard data (defaults to current year)",
    ),
    month: int = Query(
        default=None,
        ge=1,
        le=12,
        description="Month number 1-12 (defaults to current month)",
    ),
    location_id: int | None = Query(
        default=None, description="Optional location ID for filtered view (AC#5)"
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MonthlyDashboardApiResponse:
    """
    Get monthly dashboard with daily data points, top products, and summary (AC#1-10).

    **Monthly View** (drill-down from annual):
    - Returns daily data points (28-31 days depending on month)
    - Includes top 10 products by revenue
    - Shows location comparison if multi-location company
    - Year-over-year comparison if previous year data exists

    **Summary Metrics** (AC#1):
    - Total monthly revenue with growth vs previous month
    - Monthly growth percentage
    - Average ticket size

    **Daily Data** (AC#2):
    - Each day shows revenue, transactions, avg ticket
    - Day-over-day growth percentage
    - Alert levels based on performance

    **Top Products** (AC#3):
    - Top 10 products ranked by revenue
    - Shows quantity sold and % of total revenue

    **Location Comparison** (AC#4):
    - Available for company-level view only
    - Shows per-location revenue and ranking

    **Caching** (AC#7):
    - Cache hit: <50ms response
    - Cache miss: <500ms response
    - X-Cache header indicates HIT or MISS

    **Empty Days** (AC#8):
    - Days with no data show has_data: false

    Args:
        company_id: ID of the company
        year: Year for data (defaults to current year)
        month: Month number 1-12 (defaults to current month)
        location_id: Optional location ID for filtered view
        current_user: Authenticated user (from JWT)
        db: Database session

    Returns:
        Monthly dashboard data with daily points and metrics

    Raises:
        HTTPException: 404 if company or location not found
        HTTPException: 403 if user doesn't have access to company
    """
    # Default to current year and month if not provided
    now = datetime.now()
    if year is None:
        year = now.year
    if month is None:
        month = now.month

    logger.info(
        "Monthly dashboard request",
        extra={
            "company_id": company_id,
            "year": year,
            "month": month,
            "location_id": location_id,
            "user_id": str(current_user.id),
        },
    )

    # Get monthly dashboard data with caching (AC#1-10)
    dashboard_data, cache_hit = await analytics_service.get_monthly_dashboard(
        session=db,
        company_id=company_id,
        tenant_id=current_user.tenant_id,
        year=year,
        month=month,
        location_id=location_id,
    )

    # Set X-Cache header (AC#7)
    response.headers["X-Cache"] = "HIT" if cache_hit else "MISS"

    return MonthlyDashboardApiResponse(status="success", data=dashboard_data)
