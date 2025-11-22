"""
Analytics endpoints for dashboard data.

Story 3.6: Multi-Location Dashboard View Toggle
Provides dashboard metrics with location filtering support.
"""

import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models import User
from app.schemas.analytics import DashboardData, DashboardResponse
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
