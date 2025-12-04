"""
Data deletion endpoints for Story 4.5.1.

Story 4.5.1: Data Deletion by Time Period
Allows owners/admins to delete transactions for a specific location by month or day.

Endpoints:
- GET  /locations/{id}/available-periods - Get months/days with data (AC#2)
- POST /locations/{id}/deletion-preview - Preview deletion impact (AC#3)
- DELETE /locations/{id}/transactions - Execute deletion with confirmation (AC#5,6,7)
- GET  /locations/{id}/deletion-history - View deletion audit trail (AC#7)
"""

import calendar
import logging
import re
from datetime import datetime
from typing import Any

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text
from sqlmodel import select

from app.api.deps import CurrentUser, SessionDep, check_company_role, set_tenant_context
from app.models import Company, Location, User
from app.schemas.data import (
    AuditLogEntry,
    AvailablePeriod,
    AvailablePeriodsResponse,
    AvailablePeriodsResponseWrapped,
    DeletionConfirmRequest,
    DeletionHistoryResponse,
    DeletionHistoryResponseWrapped,
    DeletionPreviewRequest,
    DeletionPreviewResponse,
    DeletionPreviewResponseWrapped,
    DeletionResultResponse,
    DeletionResultResponseWrapped,
    DeletionType,
)
from app.services.aggregation_service import trigger_aggregation
from app.services.audit_service import AuditService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/data/locations", tags=["data-deletion"])

# Spanish month names for display labels
SPANISH_MONTHS = {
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


def format_month_label(year: int, month: int) -> str:
    """Format month as Spanish label: 'Enero 2024'"""
    return f"{SPANISH_MONTHS[month]} {year}"


def format_day_label(year: int, month: int, day: int) -> str:
    """Format day as Spanish label: '15 de Enero, 2024'"""
    return f"{day} de {SPANISH_MONTHS[month]}, {year}"


def parse_period(period: str, deletion_type: DeletionType) -> tuple[datetime, datetime]:
    """
    Parse period string and return start/end datetime range.

    Args:
        period: YYYY-MM for month, YYYY-MM-DD for day
        deletion_type: month or day

    Returns:
        (start_dt, end_dt) tuple for the period (inclusive)
    """
    if deletion_type == DeletionType.MONTH:
        # Parse YYYY-MM
        match = re.match(r"^(\d{4})-(\d{2})$", period)
        if not match:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Formato de período inválido. Use YYYY-MM (ej: 2024-01)",
            )
        year, month = int(match.group(1)), int(match.group(2))
        if not (1 <= month <= 12):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Mes inválido. Debe ser entre 01 y 12",
            )
        # Get first and last day of month
        _, last_day = calendar.monthrange(year, month)
        start_dt = datetime(year, month, 1, 0, 0, 0)
        end_dt = datetime(year, month, last_day, 23, 59, 59)
        return start_dt, end_dt
    else:
        # Parse YYYY-MM-DD
        match = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", period)
        if not match:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Formato de período inválido. Use YYYY-MM-DD (ej: 2024-01-15)",
            )
        year, month, day = (
            int(match.group(1)),
            int(match.group(2)),
            int(match.group(3)),
        )
        try:
            start_dt = datetime(year, month, day, 0, 0, 0)
            end_dt = datetime(year, month, day, 23, 59, 59)
            return start_dt, end_dt
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Fecha inválida",
            )


async def get_location_with_rbac(
    session: SessionDep,
    location_id: int,
    current_user: CurrentUser,
) -> tuple[Location, Company]:
    """
    Fetch location and verify user has owner/admin role for the company.

    Story 4.5.1 - AC#1: Owner and admin roles only

    Raises:
        404 if location not found
        403 if user doesn't have owner/manager role
    """
    # Fetch location with tenant context already set
    result = await session.execute(select(Location).where(Location.id == location_id))
    location = result.scalar_one_or_none()

    if not location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ubicación no encontrada",
        )

    # Fetch company
    result = await session.execute(
        select(Company).where(Company.id == location.company_id)
    )
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empresa no encontrada",
        )

    # Check user role for this company (only owner and manager can delete)
    await check_company_role(
        session,
        str(current_user.id),
        company.id,
        allowed_roles=["owner", "manager"],
    )

    return location, company


@router.get(
    "/{location_id}/available-periods",
    response_model=AvailablePeriodsResponseWrapped,
    status_code=status.HTTP_200_OK,
)
async def get_available_periods(
    location_id: int,
    session: SessionDep,
    current_user: CurrentUser,
    month: str | None = None,
) -> dict[str, Any]:
    """
    Get available months and days with transaction data for deletion.

    Story 4.5.1 - AC#2: Show list of months/days that have data

    Query params:
    - month: Optional YYYY-MM to get days within that month

    Returns:
    - List of months with transaction counts
    - List of days (if month specified) with transaction counts
    """
    # Set tenant context and verify RBAC
    await set_tenant_context(session, current_user.tenant_id)
    location, _ = await get_location_with_rbac(session, location_id, current_user)

    # Get available months with counts
    months_query = text(
        """
        SELECT
            TO_CHAR(transaction_dt, 'YYYY-MM') as period,
            EXTRACT(YEAR FROM transaction_dt)::int as year,
            EXTRACT(MONTH FROM transaction_dt)::int as month,
            COUNT(*) as transaction_count,
            COALESCE(SUM(price_total), 0) as revenue_total
        FROM transaction
        WHERE location_id = :location_id
        GROUP BY period, year, month
        ORDER BY period DESC
        LIMIT 24
    """
    )

    result = await session.execute(months_query, {"location_id": location_id})
    months_data = result.fetchall()

    months = [
        AvailablePeriod(
            period=row.period,
            label=format_month_label(row.year, row.month),
            transaction_count=row.transaction_count,
            revenue_total=float(row.revenue_total),
        )
        for row in months_data
    ]

    # Get days if month is specified
    days: list[AvailablePeriod] = []
    selected_month = None

    if month:
        # Validate month format
        match = re.match(r"^(\d{4})-(\d{2})$", month)
        if not match:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Formato de mes inválido. Use YYYY-MM",
            )

        selected_month = month
        year_num, month_num = int(match.group(1)), int(match.group(2))

        days_query = text(
            """
            SELECT
                TO_CHAR(transaction_dt, 'YYYY-MM-DD') as period,
                EXTRACT(DAY FROM transaction_dt)::int as day,
                COUNT(*) as transaction_count,
                COALESCE(SUM(price_total), 0) as revenue_total
            FROM transaction
            WHERE location_id = :location_id
              AND TO_CHAR(transaction_dt, 'YYYY-MM') = :month
            GROUP BY period, day
            ORDER BY period DESC
        """
        )

        result = await session.execute(
            days_query, {"location_id": location_id, "month": month}
        )
        days_data = result.fetchall()

        days = [
            AvailablePeriod(
                period=row.period,
                label=format_day_label(year_num, month_num, row.day),
                transaction_count=row.transaction_count,
                revenue_total=float(row.revenue_total),
            )
            for row in days_data
        ]

    response = AvailablePeriodsResponse(
        location_id=location_id,
        location_name=location.name,
        months=months,
        days=days,
        selected_month=selected_month,
    )

    return {"status": "success", "data": response}


@router.post(
    "/{location_id}/deletion-preview",
    response_model=DeletionPreviewResponseWrapped,
    status_code=status.HTTP_200_OK,
)
async def preview_deletion(
    location_id: int,
    request: DeletionPreviewRequest,
    session: SessionDep,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """
    Preview data that will be deleted without actually deleting.

    Story 4.5.1 - AC#3, AC#4: Preview before delete with impact summary

    Returns:
    - Transaction count to be deleted
    - Total revenue that will be deleted
    - Warning message in Spanish
    """
    # Set tenant context and verify RBAC
    await set_tenant_context(session, current_user.tenant_id)
    location, _ = await get_location_with_rbac(session, location_id, current_user)

    # Parse and validate period
    start_dt, end_dt = parse_period(request.period, request.deletion_type)

    # Get deletion impact
    impact_query = text(
        """
        SELECT
            COUNT(*) as transaction_count,
            COALESCE(SUM(price_total), 0) as revenue_total
        FROM transaction
        WHERE location_id = :location_id
          AND transaction_dt >= :start_dt
          AND transaction_dt <= :end_dt
    """
    )

    result = await session.execute(
        impact_query,
        {"location_id": location_id, "start_dt": start_dt, "end_dt": end_dt},
    )
    row = result.fetchone()

    transaction_count = row.transaction_count if row else 0
    revenue_total = float(row.revenue_total) if row else 0.0

    # Format period label and date range
    if request.deletion_type == DeletionType.MONTH:
        period_label = format_month_label(start_dt.year, start_dt.month)
        _, last_day = calendar.monthrange(start_dt.year, start_dt.month)
        date_range = f"1-{last_day} de {SPANISH_MONTHS[start_dt.month]} {start_dt.year}"
    else:
        period_label = format_day_label(start_dt.year, start_dt.month, start_dt.day)
        date_range = (
            f"{start_dt.day} de {SPANISH_MONTHS[start_dt.month]} {start_dt.year}"
        )

    # Warning message
    warning_message = (
        f"Esta acción eliminará permanentemente {transaction_count:,} transacciones "
        f"con un total de ${revenue_total:,.0f} CLP. Esta operación no se puede deshacer."
    )

    response = DeletionPreviewResponse(
        location_id=location_id,
        location_name=location.name,
        deletion_type=request.deletion_type,
        period=request.period,
        period_label=period_label,
        transaction_count=transaction_count,
        revenue_total=revenue_total,
        date_range=date_range,
        warning_message=warning_message,
    )

    return {"status": "success", "data": response}


@router.delete(
    "/{location_id}/transactions",
    response_model=DeletionResultResponseWrapped,
    status_code=status.HTTP_200_OK,
)
async def delete_transactions(
    location_id: int,
    request: DeletionConfirmRequest,
    session: SessionDep,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """
    Delete transactions for a period with confirmation.

    Story 4.5.1 - AC#5, AC#6, AC#7: Two-step confirmation, execute deletion, audit log

    Requirements:
    - User must type 'ELIMINAR' to confirm (AC#5)
    - Only owner/manager roles allowed (AC#1)
    - Creates audit log entry (AC#7)
    """
    # Set tenant context and verify RBAC
    await set_tenant_context(session, current_user.tenant_id)
    location, company = await get_location_with_rbac(session, location_id, current_user)

    # Verify confirmation text (AC#5)
    if request.confirmation_text.upper() != "ELIMINAR":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Para confirmar la eliminación, escriba 'ELIMINAR' exactamente",
        )

    # Parse and validate period
    start_dt, end_dt = parse_period(request.period, request.deletion_type)

    # Count rows to delete (for audit log)
    count_query = text(
        """
        SELECT COUNT(*) as count
        FROM transaction
        WHERE location_id = :location_id
          AND transaction_dt >= :start_dt
          AND transaction_dt <= :end_dt
    """
    )

    result = await session.execute(
        count_query,
        {"location_id": location_id, "start_dt": start_dt, "end_dt": end_dt},
    )
    row = result.fetchone()
    rows_to_delete = row.count if row else 0

    if rows_to_delete == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No hay transacciones en el período seleccionado",
        )

    # Execute deletion
    delete_query = text(
        """
        DELETE FROM transaction
        WHERE location_id = :location_id
          AND transaction_dt >= :start_dt
          AND transaction_dt <= :end_dt
    """
    )

    await session.execute(
        delete_query,
        {"location_id": location_id, "start_dt": start_dt, "end_dt": end_dt},
    )

    # Get user email for audit log
    result = await session.execute(select(User).where(User.id == current_user.id))
    user = result.scalar_one_or_none()
    user_email = user.email if user else None

    # Create audit log entry (AC#7)
    audit_log = await AuditService.log_data_deletion(
        session=session,
        user_id=current_user.id,
        company_id=company.id,
        location_id=location_id,
        deletion_type=request.deletion_type.value,
        period=request.period,
        rows_deleted=rows_to_delete,
        user_email=user_email,
        location_name=location.name,
    )

    await session.commit()

    logger.info(
        f"Data deletion completed: user={current_user.id}, location={location_id}, "
        f"period={request.period}, rows_deleted={rows_to_delete}, audit_id={audit_log.id}"
    )

    # Recalculate aggregates after deletion to maintain data integrity
    # This ensures dashboard metrics stay consistent with actual transactions
    try:
        logger.info(
            f"Triggering aggregate recalculation after deletion for "
            f"company_id={company.id}, location_id={location_id}"
        )
        aggregation_result = trigger_aggregation(
            company_id=company.id,
            location_id=location_id,
        )
        logger.info(
            f"Aggregate recalculation completed after deletion: "
            f"duration={aggregation_result.get('total_duration_ms', 0)}ms"
        )
    except Exception as e:
        # Log error but don't fail the deletion - aggregates will be recalculated
        # by nightly job if this fails
        logger.error(
            f"Failed to recalculate aggregates after deletion: {str(e)}",
            exc_info=True,
        )

    response = DeletionResultResponse(
        success=True,
        location_id=location_id,
        deletion_type=request.deletion_type,
        period=request.period,
        rows_deleted=rows_to_delete,
        audit_log_id=audit_log.id,
        message=f"Se eliminaron {rows_to_delete:,} transacciones exitosamente",
    )

    return {"status": "success", "data": response}


@router.get(
    "/{location_id}/deletion-history",
    response_model=DeletionHistoryResponseWrapped,
    status_code=status.HTTP_200_OK,
)
async def get_deletion_history(
    location_id: int,
    session: SessionDep,
    current_user: CurrentUser,
    limit: int = 50,
) -> dict[str, Any]:
    """
    Get deletion history for a location.

    Story 4.5.1 - AC#7: View audit trail of deletions

    Returns:
    - List of deletion audit log entries
    """
    # Set tenant context and verify RBAC
    await set_tenant_context(session, current_user.tenant_id)
    location, company = await get_location_with_rbac(session, location_id, current_user)

    # Get audit logs for this location
    audit_logs = await AuditService.get_deletion_history(
        session=session,
        company_id=company.id,
        location_id=location_id,
        limit=limit,
    )

    entries = [
        AuditLogEntry(
            id=log.id,
            action=log.action,
            user_email=log.details.get("user_email"),
            location_name=log.details.get("location_name"),
            deletion_type=log.details.get("deletion_type", ""),
            period=log.details.get("period", ""),
            rows_deleted=log.details.get("rows_deleted", 0),
            created_at=log.created_at,
        )
        for log in audit_logs
    ]

    response = DeletionHistoryResponse(
        location_id=location_id,
        entries=entries,
        total=len(entries),
    )

    return {"status": "success", "data": response}
