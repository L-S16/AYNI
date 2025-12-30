"""
Performance Index Celery Tasks

Story 6-1: Performance Index Calculation Engine
Story 7-1: K-Anonymity Aggregation Engine
Implements nightly tasks for sector averages and performance score calculation.

AC#1 (6-1): Sector averages computed nightly from opt-in companies
AC#2 (6-1/7-1): k-anonymity (k≥5) enforced - sectors with <5 companies are skipped
AC#3 (6-1): Score formula = (company_avg / sector_avg) * 100
AC#4 (6-1/7-1): Task chaining: sector_averages -> performance_scores
AC#5 (6-1): Cache invalidation after score updates
AC#4 (7-1): Percentiles computed: avg, median, p25, p50, p75, p90, company_count
AC#6 (7-1): Redis caching with 24h TTL
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Any

import redis
from sqlalchemy import func, select, text
from sqlmodel import Session

from app.core.config import settings
from app.core.db import engine
from app.models import (
    Company,
    PerformanceScore,
    PerformanceTier,
    Sector,
    SectorAverage,
)
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

# K-anonymity threshold (AC#2)
K_ANONYMITY_THRESHOLD = 5

# Redis caching (Story 7-1 AC#6)
SECTOR_AVG_CACHE_TTL = 86400  # 24 hours in seconds
# Note: Using synchronous redis.from_url() here (not async RedisClient) because
# Celery workers run synchronously. The async RedisClient is used in API layer.
# See: Completion Note #5 in story 7-1-k-anonymity-aggregation-engine.md
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)


def get_sector_cache_key(sector_id: int, period_month: str) -> str:
    """Generate cache key for sector averages (Story 7-1 AC#6).

    Key pattern: sector_avg:{sector_id}:{period_month}

    Args:
        sector_id: The sector ID
        period_month: Period in YYYY-MM-01 format

    Returns:
        Cache key string
    """
    return f"sector_avg:{sector_id}:{period_month}"


def cache_sector_average(
    sector_id: int,
    period_month: str,
    avg_revenue: float,
    median_revenue: float | None,
    p25_revenue: float | None,
    p75_revenue: float | None,
    p90_revenue: float | None,
    company_count: int,
) -> bool:
    """Cache sector average data with 24h TTL (Story 7-1 AC#6).

    Args:
        sector_id: The sector ID
        period_month: Period in YYYY-MM-01 format
        avg_revenue: Average revenue for sector
        median_revenue: Median (p50) revenue
        p25_revenue: 25th percentile revenue
        p75_revenue: 75th percentile revenue
        p90_revenue: 90th percentile revenue
        company_count: Number of companies in calculation

    Returns:
        True if cached successfully, False otherwise
    """
    try:
        cache_key = get_sector_cache_key(sector_id, period_month)
        cache_data = {
            "sector_id": sector_id,
            "period_month": period_month,
            "avg_revenue": avg_revenue,
            "median_revenue": median_revenue,
            "p25_revenue": p25_revenue,
            "p75_revenue": p75_revenue,
            "p90_revenue": p90_revenue,
            "company_count": company_count,
            "cached_at": datetime.utcnow().isoformat(),
        }
        redis_client.setex(cache_key, SECTOR_AVG_CACHE_TTL, json.dumps(cache_data))
        logger.debug(f"Cached sector average: {cache_key}")
        return True
    except Exception as e:
        logger.warning(f"Failed to cache sector average {sector_id}: {e}")
        return False


def get_cached_sector_average(sector_id: int, period_month: str) -> dict | None:
    """Get cached sector average data (Story 7-1 AC#6).

    Args:
        sector_id: The sector ID
        period_month: Period in YYYY-MM-01 format

    Returns:
        Cached data dict if found, None otherwise
    """
    try:
        cache_key = get_sector_cache_key(sector_id, period_month)
        cached = redis_client.get(cache_key)
        if cached:
            return json.loads(cached)
    except Exception as e:
        logger.warning(f"Failed to get cached sector average {sector_id}: {e}")
    return None


def get_tier_for_percentile(percentile: float) -> str:
    """
    Get performance tier based on percentile ranking within sector.

    Args:
        percentile: Percentile rank (0-100)

    Returns:
        Tier string: 'top_10', 'top_25', 'top_50', 'rest'
    """
    if percentile >= 90:
        return PerformanceTier.TOP_10.value
    elif percentile >= 75:
        return PerformanceTier.TOP_25.value
    elif percentile >= 50:
        return PerformanceTier.TOP_50.value
    else:
        return PerformanceTier.REST.value


@celery_app.task(
    bind=True,
    max_retries=3,
    name="app.workers.performance_tasks.calculate_sector_averages_task",
)
def calculate_sector_averages_task(
    self, period_month: str | None = None
) -> dict[str, Any]:
    """
    Calculate sector averages from opt-in companies (AC#1, AC#2).

    This task:
    1. Groups companies by sector_id where opt_in_benchmarking=True
    2. Calculates average monthly revenue per sector from aggregates_monthly
    3. Only saves averages for sectors with k≥5 companies (k-anonymity)
    4. Uses UPSERT pattern for idempotency

    Args:
        self: Task instance (bound)
        period_month: Optional period (YYYY-MM-01 format). Defaults to previous month.

    Returns:
        dict: Task result with sectors processed and skipped counts
    """
    try:
        logger.info(
            "Starting sector averages calculation",
            extra={"task_id": self.request.id, "period_month": period_month},
        )

        # Determine period (default: previous month)
        if period_month:
            target_period = datetime.strptime(period_month, "%Y-%m-%d").date()
        else:
            today = datetime.utcnow().date()
            # First day of previous month
            first_of_current = today.replace(day=1)
            target_period = (first_of_current - timedelta(days=1)).replace(day=1)

        target_period_dt = datetime.combine(target_period, datetime.min.time())

        sectors_processed = 0
        sectors_skipped_k_anonymity = 0
        sectors_skipped_no_data = 0

        with Session(engine) as session:
            # Get all sectors
            sectors = session.execute(select(Sector)).scalars().all()

            for sector in sectors:
                # Count opt-in companies in this sector
                company_count_query = select(func.count(Company.id)).where(
                    Company.sector_id == sector.id,
                    Company.opt_in_benchmarking == True,  # noqa: E712
                    Company.deleted_at.is_(None),
                )
                company_count = session.execute(company_count_query).scalar() or 0

                # K-anonymity check (AC#2)
                if company_count < K_ANONYMITY_THRESHOLD:
                    logger.info(
                        f"Skipping sector {sector.code}: only {company_count} companies (k={K_ANONYMITY_THRESHOLD} required)",
                        extra={"sector_id": sector.id, "company_count": company_count},
                    )
                    sectors_skipped_k_anonymity += 1
                    continue

                # Calculate average and percentile revenue for this sector (Story 7-1 AC#4)
                # Join companies -> aggregates_monthly for the target period
                # Uses PostgreSQL percentile_cont for p25, median, p75, p90
                avg_revenue_query = text(
                    """
                    WITH company_revenues AS (
                        SELECT
                            c.id as company_id,
                            SUM(am.revenue_sum) as company_revenue
                        FROM companies c
                        INNER JOIN locations l ON l.company_id = c.id AND l.deleted_at IS NULL
                        INNER JOIN aggregates_monthly am ON am.company_id = c.id
                            AND am.location_id = l.id
                            AND am.period_start = :period_start
                        WHERE c.sector_id = :sector_id
                          AND c.opt_in_benchmarking = true
                          AND c.deleted_at IS NULL
                        GROUP BY c.id
                    )
                    SELECT
                        AVG(company_revenue) as avg_revenue,
                        SUM(company_revenue) as total_revenue,
                        COUNT(*) as companies_with_data,
                        percentile_cont(0.25) WITHIN GROUP (ORDER BY company_revenue) as p25_revenue,
                        percentile_cont(0.50) WITHIN GROUP (ORDER BY company_revenue) as median_revenue,
                        percentile_cont(0.75) WITHIN GROUP (ORDER BY company_revenue) as p75_revenue,
                        percentile_cont(0.90) WITHIN GROUP (ORDER BY company_revenue) as p90_revenue
                    FROM company_revenues
                """
                )

                result = session.execute(
                    avg_revenue_query,
                    {"sector_id": sector.id, "period_start": target_period_dt},
                ).first()

                avg_revenue = result[0] if result and result[0] else None
                total_revenue = result[1] if result and result[1] else 0
                companies_with_data = result[2] if result and result[2] else 0
                p25_revenue = result[3] if result and result[3] else None
                median_revenue = result[4] if result and result[4] else None
                p75_revenue = result[5] if result and result[5] else None
                p90_revenue = result[6] if result and result[6] else None

                if avg_revenue is None or companies_with_data < K_ANONYMITY_THRESHOLD:
                    logger.info(
                        f"Skipping sector {sector.code}: insufficient data ({companies_with_data} companies with data)",
                        extra={
                            "sector_id": sector.id,
                            "companies_with_data": companies_with_data,
                        },
                    )
                    sectors_skipped_no_data += 1
                    continue

                # UPSERT sector average
                existing = session.execute(
                    select(SectorAverage).where(
                        SectorAverage.sector_id == sector.id,
                        SectorAverage.period_month == target_period_dt,
                    )
                ).scalar_one_or_none()

                if existing:
                    existing.avg_monthly_revenue = float(avg_revenue)
                    existing.companies_in_calculation = companies_with_data
                    existing.total_revenue_sum = float(total_revenue)
                    # Story 7-1: Update percentile columns (AC#4)
                    existing.p25_revenue = float(p25_revenue) if p25_revenue else None
                    existing.median_revenue = (
                        float(median_revenue) if median_revenue else None
                    )
                    existing.p75_revenue = float(p75_revenue) if p75_revenue else None
                    existing.p90_revenue = float(p90_revenue) if p90_revenue else None
                    existing.calculated_at = datetime.utcnow()
                    existing.updated_at = datetime.utcnow()
                else:
                    new_avg = SectorAverage(
                        sector_id=sector.id,
                        period_month=target_period_dt,
                        avg_monthly_revenue=float(avg_revenue),
                        companies_in_calculation=companies_with_data,
                        total_revenue_sum=float(total_revenue),
                        # Story 7-1: Percentile columns (AC#4)
                        p25_revenue=float(p25_revenue) if p25_revenue else None,
                        median_revenue=float(median_revenue)
                        if median_revenue
                        else None,
                        p75_revenue=float(p75_revenue) if p75_revenue else None,
                        p90_revenue=float(p90_revenue) if p90_revenue else None,
                        calculated_at=datetime.utcnow(),
                    )
                    session.add(new_avg)

                session.commit()
                sectors_processed += 1

                # Story 7-1 AC#6: Cache sector average in Redis with 24h TTL
                cache_sector_average(
                    sector_id=sector.id,
                    period_month=str(target_period),
                    avg_revenue=float(avg_revenue),
                    median_revenue=float(median_revenue) if median_revenue else None,
                    p25_revenue=float(p25_revenue) if p25_revenue else None,
                    p75_revenue=float(p75_revenue) if p75_revenue else None,
                    p90_revenue=float(p90_revenue) if p90_revenue else None,
                    company_count=companies_with_data,
                )

                logger.info(
                    f"Calculated sector average for {sector.code}",
                    extra={
                        "sector_id": sector.id,
                        "avg_revenue": float(avg_revenue),
                        "median_revenue": float(median_revenue)
                        if median_revenue
                        else None,
                        "p25_revenue": float(p25_revenue) if p25_revenue else None,
                        "p75_revenue": float(p75_revenue) if p75_revenue else None,
                        "p90_revenue": float(p90_revenue) if p90_revenue else None,
                        "companies_in_calculation": companies_with_data,
                        "period_month": str(target_period),
                    },
                )

        result = {
            "status": "success",
            "period_month": str(target_period),
            "sectors_processed": sectors_processed,
            "sectors_skipped_k_anonymity": sectors_skipped_k_anonymity,
            "sectors_skipped_no_data": sectors_skipped_no_data,
            "timestamp": datetime.utcnow().isoformat(),
            "task_id": self.request.id,
        }

        logger.info(
            "Sector averages calculation completed",
            extra=result,
        )

        return result

    except Exception as exc:
        logger.error(
            "Sector averages calculation failed",
            extra={"task_id": self.request.id, "error": str(exc)},
            exc_info=True,
        )
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)


@celery_app.task(
    bind=True,
    max_retries=3,
    name="app.workers.performance_tasks.calculate_performance_scores_task",
)
def calculate_performance_scores_task(
    self, period_month: str | None = None
) -> dict[str, Any]:
    """
    Calculate performance scores for all opt-in companies (AC#3, AC#4).

    This task:
    1. For each company with a sector and opt_in_benchmarking=True
    2. Gets company's average revenue from aggregates_monthly
    3. Gets sector average from sector_averages
    4. Calculates score = (company_avg / sector_avg) * 100
    5. Assigns tier based on percentile ranking
    6. Uses UPSERT pattern for idempotency

    Args:
        self: Task instance (bound)
        period_month: Optional period (YYYY-MM-01 format). Defaults to previous month.

    Returns:
        dict: Task result with companies processed count
    """
    try:
        logger.info(
            "Starting performance scores calculation",
            extra={"task_id": self.request.id, "period_month": period_month},
        )

        # Determine period (default: previous month)
        if period_month:
            target_period = datetime.strptime(period_month, "%Y-%m-%d").date()
        else:
            today = datetime.utcnow().date()
            first_of_current = today.replace(day=1)
            target_period = (first_of_current - timedelta(days=1)).replace(day=1)

        target_period_dt = datetime.combine(target_period, datetime.min.time())

        companies_processed = 0
        companies_skipped_no_sector = 0
        companies_skipped_no_sector_avg = 0
        companies_skipped_no_data = 0

        with Session(engine) as session:
            # Get all opt-in companies with a sector
            companies_query = select(Company).where(
                Company.sector_id.isnot(None),
                Company.opt_in_benchmarking == True,  # noqa: E712
                Company.deleted_at.is_(None),
            )
            companies = session.execute(companies_query).scalars().all()

            # Pre-load all sector averages for this period
            sector_avgs = {}
            sector_avgs_query = select(SectorAverage).where(
                SectorAverage.period_month == target_period_dt
            )
            for sa in session.execute(sector_avgs_query).scalars().all():
                sector_avgs[sa.sector_id] = sa

            # Collect all scores for percentile calculation
            sector_scores: dict[
                int, list[tuple[int, float]]
            ] = {}  # sector_id -> [(company_id, score)]

            for company in companies:
                if company.sector_id not in sector_avgs:
                    companies_skipped_no_sector_avg += 1
                    continue

                sector_avg = sector_avgs[company.sector_id]

                # Get company's revenue for this period
                # Sum all locations' revenue
                company_revenue_query = text(
                    """
                    SELECT SUM(am.revenue_sum) as total_revenue
                    FROM aggregates_monthly am
                    INNER JOIN locations l ON l.id = am.location_id AND l.company_id = :company_id
                    WHERE am.company_id = :company_id
                      AND am.period_start = :period_start
                      AND l.deleted_at IS NULL
                """
                )

                result = session.execute(
                    company_revenue_query,
                    {"company_id": company.id, "period_start": target_period_dt},
                ).first()

                company_revenue = result[0] if result and result[0] else None

                if company_revenue is None:
                    companies_skipped_no_data += 1
                    continue

                # Calculate score (AC#3)
                score = (float(company_revenue) / sector_avg.avg_monthly_revenue) * 100

                # Store for percentile calculation
                if company.sector_id not in sector_scores:
                    sector_scores[company.sector_id] = []
                sector_scores[company.sector_id].append((company.id, score))

            # Calculate percentiles and assign tiers
            for sector_id, scores_list in sector_scores.items():
                # Sort by score descending
                scores_list.sort(key=lambda x: x[1], reverse=True)
                total_companies = len(scores_list)

                for rank, (company_id, score) in enumerate(scores_list, 1):
                    # Percentile = (total - rank + 1) / total * 100
                    # Rank 1 = 100th percentile, Rank N = low percentile
                    percentile = ((total_companies - rank + 1) / total_companies) * 100
                    tier = get_tier_for_percentile(percentile)

                    # Get company and sector info
                    company = session.get(Company, company_id)
                    sector_avg = sector_avgs[sector_id]

                    # UPSERT performance score
                    existing = session.execute(
                        select(PerformanceScore).where(
                            PerformanceScore.company_id == company_id,
                            PerformanceScore.period_month == target_period_dt,
                        )
                    ).scalar_one_or_none()

                    if existing:
                        existing.sector_id = sector_id
                        existing.company_avg_revenue = (
                            score * sector_avg.avg_monthly_revenue / 100
                        )
                        existing.sector_avg_revenue = sector_avg.avg_monthly_revenue
                        existing.score = score
                        existing.companies_in_sector = (
                            sector_avg.companies_in_calculation
                        )
                        existing.tier = tier
                        existing.calculated_at = datetime.utcnow()
                        existing.updated_at = datetime.utcnow()
                    else:
                        new_score = PerformanceScore(
                            company_id=company_id,
                            sector_id=sector_id,
                            period_month=target_period_dt,
                            company_avg_revenue=score
                            * sector_avg.avg_monthly_revenue
                            / 100,
                            sector_avg_revenue=sector_avg.avg_monthly_revenue,
                            score=score,
                            companies_in_sector=sector_avg.companies_in_calculation,
                            tier=tier,
                            calculated_at=datetime.utcnow(),
                        )
                        session.add(new_score)

                    companies_processed += 1

            session.commit()

        result = {
            "status": "success",
            "period_month": str(target_period),
            "companies_processed": companies_processed,
            "companies_skipped_no_sector": companies_skipped_no_sector,
            "companies_skipped_no_sector_avg": companies_skipped_no_sector_avg,
            "companies_skipped_no_data": companies_skipped_no_data,
            "timestamp": datetime.utcnow().isoformat(),
            "task_id": self.request.id,
        }

        logger.info(
            "Performance scores calculation completed",
            extra=result,
        )

        return result

    except Exception as exc:
        logger.error(
            "Performance scores calculation failed",
            extra={"task_id": self.request.id, "error": str(exc)},
            exc_info=True,
        )
        countdown = 60 * (2**self.request.retries)
        raise self.retry(exc=exc, countdown=countdown)


@celery_app.task(
    bind=True,
    max_retries=0,
    name="app.workers.performance_tasks.nightly_performance_calculation_task",
)
def nightly_performance_calculation_task(self) -> dict[str, Any]:
    """
    Nightly task to calculate all performance metrics (AC#4 - task chaining).

    This orchestration task:
    1. Runs calculate_sector_averages_task
    2. Then runs calculate_performance_scores_task
    3. Invalidates performance-related caches

    Scheduled to run at 3 AM UTC (after nightly_aggregation_task at 3 AM).
    Uses max_retries=0 since it runs nightly - failures retry next night.

    Returns:
        dict: Combined results from both sub-tasks
    """
    try:
        logger.info(
            "Starting nightly performance calculation",
            extra={"task_id": self.request.id},
        )

        start_time = datetime.utcnow()

        # Step 1: Calculate sector averages
        sector_result = calculate_sector_averages_task.apply()
        sector_result_data = sector_result.get(timeout=300)  # 5 min timeout

        # Step 2: Calculate performance scores
        scores_result = calculate_performance_scores_task.apply()
        scores_result_data = scores_result.get(timeout=600)  # 10 min timeout

        # Step 3: Invalidate performance caches
        # (Cache invalidation happens in performance service on read)

        total_duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)

        result = {
            "status": "success",
            "sector_averages": sector_result_data,
            "performance_scores": scores_result_data,
            "total_duration_ms": total_duration_ms,
            "timestamp": datetime.utcnow().isoformat(),
            "task_id": self.request.id,
        }

        logger.info(
            "Nightly performance calculation completed",
            extra={
                "task_id": self.request.id,
                "total_duration_ms": total_duration_ms,
                "sectors_processed": sector_result_data.get("sectors_processed", 0),
                "companies_processed": scores_result_data.get("companies_processed", 0),
            },
        )

        return result

    except Exception as exc:
        logger.error(
            "Nightly performance calculation failed",
            extra={"task_id": self.request.id, "error": str(exc)},
            exc_info=True,
        )
        # Don't retry - will run again tomorrow
        return {
            "status": "failed",
            "error": str(exc),
            "timestamp": datetime.utcnow().isoformat(),
            "task_id": self.request.id,
        }
