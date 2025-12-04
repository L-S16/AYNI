"""
Incremental Aggregation Service for Story 4.6.1.

This service provides efficient incremental aggregation by:
- Detecting affected date ranges from newly uploaded data (AC#1)
- Calculating which periods need recalculation (AC#2)
- Using UPSERT patterns for idempotent updates (AC#3, AC#10)
- Tracking aggregation metadata on uploads (AC#4)
- Cascading recalculations through time dimensions (AC#5, AC#6)
- Optimizing for append vs replace modes (AC#8, AC#9)

Performance target: <30s for 1K new transactions (AC#7)
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING

from sqlalchemy import delete, func, select
from sqlmodel import Session

from app.core.db import engine
from app.models import (
    AggregateDaily,
    AggregateHourly,
    AggregateMonthly,
    AggregateQuarterly,
    AggregateWeekly,
    AggregateYearly,
    Transaction,
    Upload,
    UploadMode,
)
from app.services.aggregation_service import AggregationService

if TYPE_CHECKING:
    from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class AffectedDateRange:
    """Date range affected by an upload (AC#1)."""

    min_date: date
    max_date: date
    transaction_count: int
    upload_mode: UploadMode


@dataclass
class AffectedPeriods:
    """Periods affected by a date range (AC#2)."""

    hourly: list[datetime]  # Period start times
    daily: list[date]
    weekly: list[date]  # Monday of each week
    monthly: list[date]  # First of each month
    quarterly: list[date]  # First of each quarter
    yearly: list[date]  # First of each year


class IncrementalAggregationService:
    """
    Service for efficient incremental aggregation of transactions.

    Extends AggregationService with incremental-aware logic:
    - Only recalculates affected periods
    - Handles append vs replace upload modes
    - Cascades changes through time dimensions
    """

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session
        self.aggregation_service = AggregationService(session)

    def set_rls_context(self, company_id: int) -> None:
        """Set RLS context for tenant isolation."""
        self.aggregation_service.set_rls_context(company_id)

    # =========================================================================
    # AC#1: Affected Date Range Detection
    # =========================================================================

    def identify_affected_date_range(self, upload_id: int) -> AffectedDateRange | None:
        """
        Identify the min/max dates from transactions in this upload (AC#1).

        Returns None if no transactions found for this upload.
        """
        # Get upload metadata first
        upload = self.session.get(Upload, upload_id)
        if not upload:
            logger.warning(f"Upload {upload_id} not found")
            return None

        # Query MIN/MAX dates from transactions linked to this upload
        result = self.session.execute(
            select(
                func.min(Transaction.transaction_dt).label("min_date"),
                func.max(Transaction.transaction_dt).label("max_date"),
                func.count(Transaction.id).label("count"),  # type: ignore[arg-type]
            ).where(Transaction.upload_id == upload_id)  # type: ignore[arg-type]
        ).one()

        count_val: int = result.count  # type: ignore[assignment]
        if count_val == 0 or result.min_date is None:
            logger.info(f"No transactions found for upload {upload_id}")
            return None

        affected_range = AffectedDateRange(
            min_date=result.min_date.date()
            if isinstance(result.min_date, datetime)
            else result.min_date,
            max_date=result.max_date.date()
            if isinstance(result.max_date, datetime)
            else result.max_date,
            transaction_count=count_val,
            upload_mode=upload.mode,
        )

        logger.info(
            f"Affected date range for upload {upload_id}: "
            f"{affected_range.min_date} to {affected_range.max_date} "
            f"({affected_range.transaction_count} transactions, mode={affected_range.upload_mode})"
        )

        return affected_range

    # =========================================================================
    # AC#2: Delta Calculation
    # =========================================================================

    def calculate_affected_periods(
        self, date_range: AffectedDateRange
    ) -> AffectedPeriods:
        """
        Calculate which periods need recalculation based on affected date range (AC#2).

        Rules:
        - Hourly: All hours within range (if within last 7 days)
        - Daily: All days within range (if within last 90 days)
        - Weekly: All weeks containing any affected day
        - Monthly: All months containing any affected day
        - Quarterly: All quarters containing any affected month
        - Yearly: All years containing any affected month
        """
        now = datetime.now()
        today = now.date()
        seven_days_ago = today - timedelta(days=7)
        ninety_days_ago = today - timedelta(days=90)

        # Hourly periods (only if within last 7 days)
        hourly_periods: list[datetime] = []
        if date_range.max_date >= seven_days_ago:
            hourly_start = max(date_range.min_date, seven_days_ago)
            current = datetime.combine(hourly_start, datetime.min.time())
            end_dt = datetime.combine(date_range.max_date, datetime.max.time())
            while current <= end_dt:
                hourly_periods.append(current)
                current += timedelta(hours=1)

        # Daily periods (only if within last 90 days)
        daily_periods: list[date] = []
        if date_range.max_date >= ninety_days_ago:
            daily_start = max(date_range.min_date, ninety_days_ago)
            current_date = daily_start
            while current_date <= date_range.max_date:
                daily_periods.append(current_date)
                current_date += timedelta(days=1)

        # Weekly periods (Monday start)
        weekly_periods = self._calculate_affected_weekly_periods(
            date_range.min_date, date_range.max_date
        )

        # Monthly periods
        monthly_periods = self._calculate_affected_monthly_periods(
            date_range.min_date, date_range.max_date
        )

        # Quarterly periods
        quarterly_periods = self._calculate_affected_quarterly_periods(
            date_range.min_date, date_range.max_date
        )

        # Yearly periods
        yearly_periods = self._calculate_affected_yearly_periods(
            date_range.min_date, date_range.max_date
        )

        affected = AffectedPeriods(
            hourly=hourly_periods,
            daily=daily_periods,
            weekly=weekly_periods,
            monthly=monthly_periods,
            quarterly=quarterly_periods,
            yearly=yearly_periods,
        )

        logger.info(
            f"Affected periods calculated: "
            f"hourly={len(hourly_periods)}, daily={len(daily_periods)}, "
            f"weekly={len(weekly_periods)}, monthly={len(monthly_periods)}, "
            f"quarterly={len(quarterly_periods)}, yearly={len(yearly_periods)}"
        )

        return affected

    def _calculate_affected_weekly_periods(
        self, min_date: date, max_date: date
    ) -> list[date]:
        """Return week_start_dates (Monday) for all weeks containing affected days."""
        # Find Monday of the week containing min_date
        week_start = min_date - timedelta(days=min_date.weekday())

        affected_weeks: list[date] = []
        while week_start <= max_date:
            affected_weeks.append(week_start)
            week_start += timedelta(days=7)

        return affected_weeks

    def _calculate_affected_monthly_periods(
        self, min_date: date, max_date: date
    ) -> list[date]:
        """Return first-of-month dates for all months containing affected days."""
        affected_months: list[date] = []

        current = date(min_date.year, min_date.month, 1)
        end_month = date(max_date.year, max_date.month, 1)

        while current <= end_month:
            affected_months.append(current)
            # Move to next month
            if current.month == 12:
                current = date(current.year + 1, 1, 1)
            else:
                current = date(current.year, current.month + 1, 1)

        return affected_months

    def _calculate_affected_quarterly_periods(
        self, min_date: date, max_date: date
    ) -> list[date]:
        """Return first-of-quarter dates for all quarters containing affected days."""
        affected_quarters: list[date] = []

        # Calculate quarter start for min_date
        quarter_month = ((min_date.month - 1) // 3) * 3 + 1
        current = date(min_date.year, quarter_month, 1)

        # Calculate quarter start for max_date
        end_quarter_month = ((max_date.month - 1) // 3) * 3 + 1
        end_quarter = date(max_date.year, end_quarter_month, 1)

        while current <= end_quarter:
            affected_quarters.append(current)
            # Move to next quarter
            if current.month >= 10:
                current = date(current.year + 1, 1, 1)
            else:
                current = date(current.year, current.month + 3, 1)

        return affected_quarters

    def _calculate_affected_yearly_periods(
        self, min_date: date, max_date: date
    ) -> list[date]:
        """Return first-of-year dates for all years containing affected days."""
        affected_years: list[date] = []

        for year in range(min_date.year, max_date.year + 1):
            affected_years.append(date(year, 1, 1))

        return affected_years

    # =========================================================================
    # AC#8 & AC#9: Upload Mode Handling
    # =========================================================================

    def has_date_overlap(
        self,
        company_id: int,
        location_id: int,
        min_date: date,
        max_date: date,
    ) -> bool:
        """Check if any existing aggregates overlap with new date range (AC#8)."""
        result = self.session.execute(
            select(func.count(AggregateDaily.id))  # type: ignore[arg-type]
            .where(AggregateDaily.company_id == company_id)  # type: ignore[arg-type]
            .where(AggregateDaily.location_id == location_id)  # type: ignore[arg-type]
            .where(func.date(AggregateDaily.period_start) >= min_date)
            .where(func.date(AggregateDaily.period_start) <= max_date)
        )
        count = result.scalar() or 0
        return count > 0

    def delete_location_aggregates(
        self, company_id: int, location_id: int
    ) -> dict[str, int]:
        """
        Delete all aggregates for a location (AC#9 - Replace mode).

        Returns count of deleted records per table.
        """
        deleted_counts: dict[str, int] = {}

        for model_class in [
            AggregateHourly,
            AggregateDaily,
            AggregateWeekly,
            AggregateMonthly,
            AggregateQuarterly,
            AggregateYearly,
        ]:
            stmt = (
                delete(model_class)
                .where(model_class.company_id == company_id)  # type: ignore[arg-type]
                .where(model_class.location_id == location_id)  # type: ignore[arg-type]
            )
            cursor_result = self.session.execute(stmt)
            table_name: str = model_class.__tablename__  # type: ignore[assignment]
            deleted_counts[table_name] = getattr(cursor_result, "rowcount", 0) or 0

        self.session.commit()

        logger.info(
            f"Deleted aggregates for company={company_id}, location={location_id}: "
            f"{deleted_counts}"
        )

        return deleted_counts

    # =========================================================================
    # AC#4: Upload Tracking
    # =========================================================================

    def update_upload_tracking(
        self,
        upload_id: int,
        min_date: date,
        max_date: date,
        duration_ms: int,
    ) -> None:
        """
        Update upload record with aggregation metadata (AC#4).

        Note: Uses existing columns data_date_min, data_date_max, aggregated_at
        from the Upload model.
        """
        upload = self.session.get(Upload, upload_id)
        if upload:
            upload.data_date_min = datetime.combine(min_date, datetime.min.time())
            upload.data_date_max = datetime.combine(max_date, datetime.min.time())
            upload.aggregated_at = datetime.utcnow()
            # Note: aggregation_duration_ms would need a migration to add
            self.session.commit()

            logger.info(
                f"Updated upload {upload_id} tracking: "
                f"date_range={min_date} to {max_date}, "
                f"aggregated_at={upload.aggregated_at}"
            )

    # =========================================================================
    # Main Entry Point
    # =========================================================================

    def aggregate_incrementally(
        self,
        company_id: int,
        location_id: int,
        upload_id: int,
    ) -> dict[str, Any]:
        """
        Perform incremental aggregation for a specific upload.

        This is the main entry point that:
        1. Identifies affected date range (AC#1)
        2. Handles upload mode (AC#8, AC#9)
        3. Calculates affected periods (AC#2)
        4. Performs UPSERT aggregation (AC#3, AC#10)
        5. Cascades to higher dimensions (AC#5)
        6. Fixes growth percentages (AC#6)
        7. Updates tracking (AC#4)

        Returns aggregation statistics.
        """
        start_time = datetime.utcnow()

        # Set RLS context
        self.set_rls_context(company_id)

        # Step 1: Identify affected date range (AC#1)
        affected_range = self.identify_affected_date_range(upload_id)
        if affected_range is None:
            logger.info(f"No data to aggregate for upload {upload_id}")
            return {"status": "skipped", "reason": "no_transactions"}

        # Step 2: Handle upload mode (AC#8, AC#9)
        if affected_range.upload_mode == UploadMode.REPLACE:
            # Replace mode: delete existing aggregates for this location
            logger.info(f"Replace mode: deleting aggregates for location {location_id}")
            deleted = self.delete_location_aggregates(company_id, location_id)

            # Full recalculation for this location
            logger.info(f"Replace mode: full recalculation for location {location_id}")
            results = self.aggregation_service.aggregate_all(
                company_id=company_id,
                location_id=location_id,
                incremental=False,  # Full recalc
            )
            results["mode"] = "replace"
            results["deleted_aggregates"] = deleted

        else:
            # Append mode (default)
            # Step 3: Check for overlap (AC#8)
            has_overlap = self.has_date_overlap(
                company_id,
                location_id,
                affected_range.min_date,
                affected_range.max_date,
            )

            # Step 4: Calculate affected periods (AC#2)
            affected_periods = self.calculate_affected_periods(affected_range)

            # Step 5: Convert to datetime for aggregation service
            affected_start = datetime.combine(
                affected_range.min_date, datetime.min.time()
            )
            affected_end = datetime.combine(
                affected_range.max_date, datetime.max.time()
            )

            # Step 6: Perform incremental aggregation (AC#3, AC#5, AC#6, AC#10)
            logger.info(
                f"Append mode ({'UPSERT' if has_overlap else 'INSERT'}): "
                f"incremental aggregation for {affected_range.transaction_count} transactions"
            )

            results = self.aggregation_service.aggregate_all(
                company_id=company_id,
                location_id=location_id,
                incremental=True,
                affected_start=affected_start,
                affected_end=affected_end,
            )
            results["mode"] = "append"
            results["has_overlap"] = has_overlap
            results["affected_periods"] = {
                "hourly": len(affected_periods.hourly),
                "daily": len(affected_periods.daily),
                "weekly": len(affected_periods.weekly),
                "monthly": len(affected_periods.monthly),
                "quarterly": len(affected_periods.quarterly),
                "yearly": len(affected_periods.yearly),
            }

        # Step 7: Update upload tracking (AC#4)
        duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        self.update_upload_tracking(
            upload_id=upload_id,
            min_date=affected_range.min_date,
            max_date=affected_range.max_date,
            duration_ms=duration_ms,
        )

        results["upload_id"] = upload_id
        results["date_range"] = {
            "min": affected_range.min_date.isoformat(),
            "max": affected_range.max_date.isoformat(),
        }
        results["transaction_count"] = affected_range.transaction_count

        logger.info(
            f"Incremental aggregation completed for upload {upload_id}: "
            f"mode={results.get('mode')}, duration={duration_ms}ms"
        )

        return results


def trigger_incremental_aggregation(
    company_id: int,
    location_id: int,
    upload_id: int,
) -> dict[str, Any]:
    """
    Trigger incremental aggregation for a specific upload.

    This is the entry point called from enrichment tasks.

    Args:
        company_id: Company ID for tenant context
        location_id: Location ID to aggregate
        upload_id: Upload ID to process incrementally

    Returns:
        dict: Aggregation results
    """
    logger.info(
        f"Incremental aggregation triggered for "
        f"company_id={company_id}, location_id={location_id}, upload_id={upload_id}"
    )

    with Session(engine) as session:
        service = IncrementalAggregationService(session)
        return service.aggregate_incrementally(
            company_id=company_id,
            location_id=location_id,
            upload_id=upload_id,
        )
