"""
Aggregation service for Story 4.6: Multi-Temporal Aggregation Pipeline.

This service calculates pre-aggregated metrics across 6 time dimensions:
- Hourly: Last 7 days (168 hours)
- Daily: Last 90 days
- Weekly: Last 52 weeks
- Monthly: All time
- Quarterly: All time
- Yearly: All time

Metrics calculated:
- revenue_sum: SUM(price_total)
- transaction_count: COUNT(DISTINCT transaction_id, transaction_dt)
- avg_transaction_value: revenue_sum / transaction_count
- quantity_sum: SUM(quantity)
- cost_sum: SUM(cost_total)
- margin_sum: SUM(margin)
- revenue_growth_pct: (current - previous) / previous * 100
- transaction_growth_pct: (current - previous) / previous * 100

Performance requirements (NFR1.6):
- 1M transactions aggregated in < 5 minutes
- Batch processing in 10K chunks
- Redis caching with 1h TTL (AC#8)
"""
import json
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Any

import redis
from sqlalchemy import func, literal_column, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlmodel import Session

from app.core.config import settings
from app.core.metrics import (
    aggregation_duration_seconds,
    aggregations_total,
    cache_hits_total,
    cache_misses_total,
    periods_aggregated_total,
)
from app.models import (
    AggregateDaily,
    AggregateHourly,
    AggregateMonthly,
    AggregateQuarterly,
    AggregateWeekly,
    AggregateYearly,
    Transaction,
)

logger = logging.getLogger(__name__)

# Redis client for caching (AC#8)
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)

# Cache TTL in seconds (1 hour)
CACHE_TTL_SECONDS = 3600


class TimeGranularity(str, Enum):
    """Time granularity for aggregations."""

    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


# Mapping of granularity to model class
GRANULARITY_MODEL_MAP = {
    TimeGranularity.HOURLY: AggregateHourly,
    TimeGranularity.DAILY: AggregateDaily,
    TimeGranularity.WEEKLY: AggregateWeekly,
    TimeGranularity.MONTHLY: AggregateMonthly,
    TimeGranularity.QUARTERLY: AggregateQuarterly,
    TimeGranularity.YEARLY: AggregateYearly,
}


class AggregationService:
    """
    Service for calculating and storing multi-temporal aggregates.

    Usage:
        service = AggregationService(session)
        service.aggregate_all(company_id=1, location_id=1)
    """

    def __init__(self, session: Session):
        """Initialize with database session."""
        self.session = session

    def set_rls_context(self, company_id: int) -> None:
        """Set RLS context for the session (AC#6)."""
        self.session.execute(
            text(f"SELECT set_config('app.current_tenant', '{company_id}', false)")
        )
        logger.debug(f"RLS context set for company_id={company_id}")

    def aggregate_all(
        self,
        company_id: int,
        location_id: int,
        incremental: bool = False,
        affected_start: datetime | None = None,
        affected_end: datetime | None = None,
    ) -> dict[str, Any]:
        """
        Aggregate transactions across all 6 time dimensions.

        Args:
            company_id: Company ID for tenant context
            location_id: Location ID to aggregate
            incremental: If True, only recalculate affected periods
            affected_start: Start of affected date range (for incremental)
            affected_end: End of affected date range (for incremental)

        Returns:
            dict with aggregation stats for each granularity
        """
        start_time = datetime.utcnow()

        # Set RLS context (AC#6)
        self.set_rls_context(company_id)

        results = {}

        # Calculate aggregates for each granularity
        for granularity in TimeGranularity:
            try:
                granularity_start = datetime.utcnow()

                count = self._aggregate_granularity(
                    company_id=company_id,
                    location_id=location_id,
                    granularity=granularity,
                    incremental=incremental,
                    affected_start=affected_start,
                    affected_end=affected_end,
                )

                granularity_duration_ms = int(
                    (datetime.utcnow() - granularity_start).total_seconds() * 1000
                )

                results[granularity.value] = {
                    "periods_calculated": count,
                    "duration_ms": granularity_duration_ms,
                }

                # Emit Prometheus metrics (AC#9)
                company_id_str = str(company_id)
                aggregations_total.labels(
                    status="success",
                    granularity=granularity.value,
                    company_id=company_id_str,
                ).inc()
                aggregation_duration_seconds.labels(
                    granularity=granularity.value, company_id=company_id_str
                ).observe(granularity_duration_ms / 1000)
                periods_aggregated_total.labels(
                    granularity=granularity.value, company_id=company_id_str
                ).inc(count)

                logger.info(
                    f"Aggregation completed for {granularity.value}",
                    extra={
                        "company_id": company_id,
                        "location_id": location_id,
                        "granularity": granularity.value,
                        "periods_calculated": count,
                        "duration_ms": granularity_duration_ms,
                    },
                )

            except Exception as e:
                # Rollback the failed transaction to allow subsequent queries
                self.session.rollback()

                # Emit error metrics (AC#9)
                aggregations_total.labels(
                    status="error",
                    granularity=granularity.value,
                    company_id=str(company_id),
                ).inc()

                logger.error(
                    f"Aggregation failed for {granularity.value}: {str(e)}",
                    extra={
                        "company_id": company_id,
                        "location_id": location_id,
                        "granularity": granularity.value,
                        "error": str(e),
                    },
                    exc_info=True,
                )
                results[granularity.value] = {"error": str(e)}

                # Re-set RLS context after rollback (it's cleared on rollback)
                self.set_rls_context(company_id)

        # Calculate growth percentages after all base aggregates
        self._calculate_growth_percentages(company_id, location_id)

        # Invalidate Redis cache for this company/location (AC#8)
        self._invalidate_cache(company_id, location_id)

        total_duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        results["total_duration_ms"] = total_duration_ms

        logger.info(
            "Full aggregation completed",
            extra={
                "company_id": company_id,
                "location_id": location_id,
                "total_duration_ms": total_duration_ms,
                "results": results,
            },
        )

        return results

    def _aggregate_granularity(
        self,
        company_id: int,
        location_id: int,
        granularity: TimeGranularity,
        incremental: bool = False,
        affected_start: datetime | None = None,
        affected_end: datetime | None = None,
    ) -> int:
        """
        Calculate aggregates for a single time granularity.

        Returns:
            Number of periods calculated
        """
        model_class = GRANULARITY_MODEL_MAP[granularity]

        # Get the date_trunc format for this granularity
        trunc_format = self._get_trunc_format(granularity)

        # Build the aggregation query using SQL window functions
        # Define date_trunc expression once to ensure consistent parameterization
        period_expr = func.date_trunc(
            literal_column(f"'{trunc_format}'"), Transaction.transaction_dt
        ).label("period_start")

        # Group by truncated period_start
        query = select(
            period_expr,
            func.sum(Transaction.price_total).label("revenue_sum"),
            func.count(func.distinct(Transaction.id)).label("transaction_count"),
            func.sum(Transaction.quantity).label("quantity_sum"),
            func.sum(Transaction.cost_total).label("cost_sum"),
            func.sum(Transaction.margin).label("margin_sum"),
        ).where(
            Transaction.company_id == company_id,
            Transaction.location_id == location_id,
        )

        # For incremental updates, only aggregate affected periods (AC#10)
        if incremental and affected_start and affected_end:
            # Extend range to full periods that might be affected
            period_start_val = self._truncate_to_period(affected_start, granularity)
            period_end_val = self._truncate_to_period(affected_end, granularity)

            query = query.where(
                Transaction.transaction_dt >= period_start_val,
                Transaction.transaction_dt <= period_end_val,
            )

        # Group by the same expression (use literal_column to reference by position)
        query = query.group_by(literal_column("1"))

        # Execute query
        results = self.session.execute(query).fetchall()

        # UPSERT aggregates into the target table
        periods_calculated = 0
        for row in results:
            period_start = row.period_start
            revenue_sum = row.revenue_sum or Decimal("0")
            transaction_count = row.transaction_count or 0
            quantity_sum = row.quantity_sum
            cost_sum = row.cost_sum
            margin_sum = row.margin_sum

            # Calculate avg_transaction_value
            avg_transaction_value = None
            if transaction_count > 0:
                avg_transaction_value = float(revenue_sum) / transaction_count

            # Build UPSERT statement (AC#10)
            stmt = insert(model_class).values(
                company_id=company_id,
                location_id=location_id,
                period_start=period_start,
                revenue_sum=float(revenue_sum),
                transaction_count=transaction_count,
                avg_transaction_value=avg_transaction_value,
                quantity_sum=float(quantity_sum) if quantity_sum else None,
                cost_sum=float(cost_sum) if cost_sum else None,
                margin_sum=float(margin_sum) if margin_sum else None,
                updated_at=datetime.utcnow(),
            )

            # ON CONFLICT DO UPDATE (UPSERT pattern)
            stmt = stmt.on_conflict_do_update(
                index_elements=["company_id", "location_id", "period_start"],
                set_={
                    "revenue_sum": float(revenue_sum),
                    "transaction_count": transaction_count,
                    "avg_transaction_value": avg_transaction_value,
                    "quantity_sum": float(quantity_sum) if quantity_sum else None,
                    "cost_sum": float(cost_sum) if cost_sum else None,
                    "margin_sum": float(margin_sum) if margin_sum else None,
                    "updated_at": datetime.utcnow(),
                },
            )

            self.session.execute(stmt)
            periods_calculated += 1

        self.session.commit()
        return periods_calculated

    def _calculate_growth_percentages(self, company_id: int, location_id: int) -> None:
        """
        Calculate growth percentages using SQL window functions (AC#5).

        Growth = (current - previous) / previous * 100
        """
        for granularity in TimeGranularity:
            model_class = GRANULARITY_MODEL_MAP[granularity]
            table_name = model_class.__tablename__

            # Use SQL window function LAG to get previous period values
            # Then calculate growth percentage
            update_sql = text(
                f"""
                WITH growth_calc AS (
                    SELECT
                        id,
                        revenue_sum,
                        transaction_count,
                        LAG(revenue_sum) OVER (
                            PARTITION BY company_id, location_id
                            ORDER BY period_start
                        ) AS prev_revenue,
                        LAG(transaction_count) OVER (
                            PARTITION BY company_id, location_id
                            ORDER BY period_start
                        ) AS prev_transaction_count
                    FROM {table_name}
                    WHERE company_id = :company_id
                      AND location_id = :location_id
                )
                UPDATE {table_name} t
                SET
                    revenue_growth_pct = CASE
                        WHEN g.prev_revenue > 0 AND g.prev_revenue IS NOT NULL
                        THEN ((g.revenue_sum - g.prev_revenue) / g.prev_revenue * 100)
                        ELSE NULL
                    END,
                    transaction_growth_pct = CASE
                        WHEN g.prev_transaction_count > 0 AND g.prev_transaction_count IS NOT NULL
                        THEN ((g.transaction_count - g.prev_transaction_count)::NUMERIC / g.prev_transaction_count * 100)
                        ELSE NULL
                    END,
                    updated_at = NOW()
                FROM growth_calc g
                WHERE t.id = g.id
            """
            )

            self.session.execute(
                update_sql,
                {"company_id": company_id, "location_id": location_id},
            )

        self.session.commit()

    def _get_trunc_format(self, granularity: TimeGranularity) -> str:
        """Get PostgreSQL date_trunc format for granularity."""
        return {
            TimeGranularity.HOURLY: "hour",
            TimeGranularity.DAILY: "day",
            TimeGranularity.WEEKLY: "week",
            TimeGranularity.MONTHLY: "month",
            TimeGranularity.QUARTERLY: "quarter",
            TimeGranularity.YEARLY: "year",
        }[granularity]

    def _truncate_to_period(
        self, dt: datetime, granularity: TimeGranularity
    ) -> datetime:
        """Truncate datetime to start of period."""
        if granularity == TimeGranularity.HOURLY:
            return dt.replace(minute=0, second=0, microsecond=0)
        elif granularity == TimeGranularity.DAILY:
            return dt.replace(hour=0, minute=0, second=0, microsecond=0)
        elif granularity == TimeGranularity.WEEKLY:
            # Monday start
            days_since_monday = dt.weekday()
            return (dt - timedelta(days=days_since_monday)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
        elif granularity == TimeGranularity.MONTHLY:
            return dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        elif granularity == TimeGranularity.QUARTERLY:
            quarter_month = ((dt.month - 1) // 3) * 3 + 1
            return dt.replace(
                month=quarter_month, day=1, hour=0, minute=0, second=0, microsecond=0
            )
        elif granularity == TimeGranularity.YEARLY:
            return dt.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
        return dt

    def _invalidate_cache(self, company_id: int, location_id: int) -> None:
        """Invalidate Redis cache for company/location aggregates (AC#8)."""
        try:
            # Delete all cache keys matching this company/location pattern
            pattern = f"aggregates:{company_id}:{location_id}:*"
            cursor = 0
            deleted_count = 0

            while True:
                cursor, keys = redis_client.scan(cursor, match=pattern, count=100)
                if keys:
                    redis_client.delete(*keys)
                    deleted_count += len(keys)
                if cursor == 0:
                    break

            if deleted_count > 0:
                logger.info(
                    f"Invalidated {deleted_count} cache keys for company={company_id}, location={location_id}"
                )
        except Exception as e:
            # Cache invalidation is not critical - log and continue
            logger.warning(f"Failed to invalidate cache: {str(e)}")

    def get_cached_aggregates(
        self,
        company_id: int,
        location_id: int,
        granularity: TimeGranularity,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> list[dict[str, Any]] | None:
        """
        Get aggregates from Redis cache (AC#8).

        Returns None if cache miss, list of aggregates if hit.
        """
        cache_key = self._build_cache_key(
            company_id, location_id, granularity, start_date, end_date
        )
        company_id_str = str(company_id)

        try:
            cached = redis_client.get(cache_key)
            if cached:
                logger.debug(f"Cache hit: {cache_key}")
                # Emit cache hit metric (AC#9)
                cache_hits_total.labels(company_id=company_id_str).inc()
                return json.loads(cached)
            else:
                # Emit cache miss metric (AC#9)
                cache_misses_total.labels(company_id=company_id_str).inc()
        except Exception as e:
            logger.warning(f"Cache read failed: {str(e)}")
            # Count as cache miss on error
            cache_misses_total.labels(company_id=company_id_str).inc()

        return None

    def set_cached_aggregates(
        self,
        company_id: int,
        location_id: int,
        granularity: TimeGranularity,
        data: list[dict[str, Any]],
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> None:
        """
        Store aggregates in Redis cache (AC#8).

        Cache TTL: 1 hour
        """
        cache_key = self._build_cache_key(
            company_id, location_id, granularity, start_date, end_date
        )

        try:
            redis_client.setex(
                cache_key, CACHE_TTL_SECONDS, json.dumps(data, default=str)
            )
            logger.debug(f"Cache set: {cache_key}")
        except Exception as e:
            logger.warning(f"Cache write failed: {str(e)}")

    def _build_cache_key(
        self,
        company_id: int,
        location_id: int,
        granularity: TimeGranularity,
        start_date: datetime | None,
        end_date: datetime | None,
    ) -> str:
        """Build Redis cache key for aggregates."""
        start_str = start_date.isoformat() if start_date else "none"
        end_str = end_date.isoformat() if end_date else "none"
        return f"aggregates:{company_id}:{location_id}:{granularity.value}:{start_str}:{end_str}"

    def get_aggregates(
        self,
        company_id: int,
        location_id: int,
        granularity: TimeGranularity,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        use_cache: bool = True,
    ) -> list[dict[str, Any]]:
        """
        Get aggregates for a company/location with optional date range.

        Checks Redis cache first (AC#8), falls back to database.
        """
        # Check cache first
        if use_cache:
            cached = self.get_cached_aggregates(
                company_id, location_id, granularity, start_date, end_date
            )
            if cached is not None:
                return cached

        # Set RLS context
        self.set_rls_context(company_id)

        # Query database
        model_class = GRANULARITY_MODEL_MAP[granularity]

        query = select(model_class).where(
            model_class.company_id == company_id,
            model_class.location_id == location_id,
        )

        if start_date:
            query = query.where(model_class.period_start >= start_date)
        if end_date:
            query = query.where(model_class.period_start <= end_date)

        query = query.order_by(model_class.period_start.desc())

        results = self.session.execute(query).scalars().all()

        # Convert to dict list
        data = [
            {
                "id": r.id,
                "period_start": r.period_start.isoformat(),
                "revenue_sum": float(r.revenue_sum),
                "transaction_count": r.transaction_count,
                "avg_transaction_value": (
                    float(r.avg_transaction_value) if r.avg_transaction_value else None
                ),
                "quantity_sum": float(r.quantity_sum) if r.quantity_sum else None,
                "cost_sum": float(r.cost_sum) if r.cost_sum else None,
                "margin_sum": float(r.margin_sum) if r.margin_sum else None,
                "revenue_growth_pct": (
                    float(r.revenue_growth_pct) if r.revenue_growth_pct else None
                ),
                "transaction_growth_pct": (
                    float(r.transaction_growth_pct)
                    if r.transaction_growth_pct
                    else None
                ),
            }
            for r in results
        ]

        # Store in cache
        if use_cache:
            self.set_cached_aggregates(
                company_id, location_id, granularity, data, start_date, end_date
            )

        return data


def trigger_aggregation(company_id: int, location_id: int) -> dict[str, Any]:
    """
    Trigger aggregation for a company/location (called from process_csv_task).

    This is the main entry point for Story 4.5 integration.

    Args:
        company_id: Company ID for tenant context
        location_id: Location ID to aggregate

    Returns:
        dict: Aggregation results
    """
    from app.core.db import engine

    logger.info(
        f"Aggregation triggered for company_id={company_id}, location_id={location_id}"
    )

    with Session(engine) as session:
        service = AggregationService(session)
        return service.aggregate_all(company_id=company_id, location_id=location_id)
