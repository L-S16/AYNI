"""
Audit Service for compliance logging.

Story 4.5.1: Data Deletion by Time Period
Provides audit trail for data deletion and other sensitive operations (AC#7)
"""

import logging
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog

logger = logging.getLogger(__name__)


class AuditService:
    """Service for creating and querying audit logs."""

    # Action constants for type safety
    ACTION_DATA_DELETION = "data_deletion"
    ACTION_DATA_EXPORT = "data_export"
    ACTION_BULK_UPDATE = "bulk_update"
    # Story 4.7: CSV File Cleanup action (AC#7)
    ACTION_CSV_CLEANUP = "csv_cleanup"

    @staticmethod
    async def log_data_deletion(
        session: AsyncSession,
        user_id: uuid.UUID,
        company_id: int,
        location_id: int,
        deletion_type: str,  # "month" or "day"
        period: str,  # e.g., "2024-01" or "2024-01-15"
        rows_deleted: int,
        user_email: str | None = None,
        location_name: str | None = None,
    ) -> AuditLog:
        """
        Log a data deletion action for compliance tracking.

        Args:
            session: Database session
            user_id: UUID of user performing deletion
            company_id: Company ID
            location_id: Location ID where data was deleted
            deletion_type: "month" or "day"
            period: Period string (YYYY-MM for month, YYYY-MM-DD for day)
            rows_deleted: Number of transactions deleted
            user_email: Optional user email for audit record
            location_name: Optional location name for audit record

        Returns:
            Created AuditLog record
        """
        details: dict[str, Any] = {
            "deletion_type": deletion_type,
            "period": period,
            "rows_deleted": rows_deleted,
            "timestamp": datetime.utcnow().isoformat(),
        }

        # Include optional context
        if user_email:
            details["user_email"] = user_email
        if location_name:
            details["location_name"] = location_name

        audit_log = AuditLog(
            action=AuditService.ACTION_DATA_DELETION,
            user_id=user_id,
            company_id=company_id,
            location_id=location_id,
            details=details,
        )

        session.add(audit_log)
        await session.flush()

        logger.info(
            f"Audit log created: {AuditService.ACTION_DATA_DELETION} - "
            f"user={user_id}, location={location_id}, period={period}, "
            f"rows_deleted={rows_deleted}"
        )

        return audit_log

    @staticmethod
    async def get_deletion_history(
        session: AsyncSession,
        company_id: int,
        location_id: int | None = None,
        limit: int = 50,
    ) -> list[AuditLog]:
        """
        Get deletion history for a company/location.

        Args:
            session: Database session
            company_id: Company ID
            location_id: Optional location ID to filter
            limit: Maximum records to return

        Returns:
            List of AuditLog records ordered by created_at DESC
        """
        from sqlmodel import select

        query = (
            select(AuditLog)
            .where(AuditLog.company_id == company_id)
            .where(AuditLog.action == AuditService.ACTION_DATA_DELETION)
            .order_by(AuditLog.created_at.desc())
            .limit(limit)
        )

        if location_id is not None:
            query = query.where(AuditLog.location_id == location_id)

        result = await session.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def log_csv_cleanup(
        session: AsyncSession,
        deleted_count: int,
        failed_count: int,
        skipped_count: int,
        duration_ms: int,
    ) -> AuditLog:
        """
        Log a CSV cleanup task completion for compliance tracking.

        Story 4.7 - AC#7: Audit logging for CSV cleanup

        Args:
            session: Database session
            deleted_count: Number of CSV files successfully deleted
            failed_count: Number of files that failed to delete
            skipped_count: Number of files skipped (security/path validation)
            duration_ms: Total task duration in milliseconds

        Returns:
            Created AuditLog record
        """
        details: dict[str, Any] = {
            "deleted_count": deleted_count,
            "failed_count": failed_count,
            "skipped_count": skipped_count,
            "duration_ms": duration_ms,
            "timestamp": datetime.utcnow().isoformat(),
        }

        audit_log = AuditLog(
            action=AuditService.ACTION_CSV_CLEANUP,
            user_id=None,  # System task, no user
            company_id=None,  # Cross-company task
            location_id=None,  # Cross-location task
            details=details,
        )

        session.add(audit_log)
        await session.flush()

        logger.info(
            f"Audit log created: {AuditService.ACTION_CSV_CLEANUP} - "
            f"deleted={deleted_count}, failed={failed_count}, skipped={skipped_count}, "
            f"duration_ms={duration_ms}"
        )

        return audit_log
