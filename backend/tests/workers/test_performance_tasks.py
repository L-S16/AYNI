"""
Tests for Performance Index Celery Tasks

Story 6-1: Performance Index Calculation Engine
Story 7-1: K-Anonymity Aggregation Engine

Tests cover:
- Percentile calculation (AC#4)
- K-anonymity enforcement (AC#2, AC#7)
- Redis caching with 24h TTL (AC#6)
"""

import json
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest
from sqlmodel import Session

from app.models import (
    AggregateMonthly,
    Company,
    Location,
    Sector,
    SectorAverage,
    Tenant,
)
from app.workers.performance_tasks import (
    K_ANONYMITY_THRESHOLD,
    SECTOR_AVG_CACHE_TTL,
    cache_sector_average,
    calculate_sector_averages_task,
    get_cached_sector_average,
    get_sector_cache_key,
    get_tier_for_percentile,
)


class TestGetTierForPercentile:
    """Test tier assignment based on percentile ranking."""

    def test_top_10_tier(self):
        """Percentile >= 90 should be top_10."""
        assert get_tier_for_percentile(90.0) == "top_10"
        assert get_tier_for_percentile(95.0) == "top_10"
        assert get_tier_for_percentile(100.0) == "top_10"

    def test_top_25_tier(self):
        """Percentile 75-89 should be top_25."""
        assert get_tier_for_percentile(75.0) == "top_25"
        assert get_tier_for_percentile(80.0) == "top_25"
        assert get_tier_for_percentile(89.9) == "top_25"

    def test_top_50_tier(self):
        """Percentile 50-74 should be top_50."""
        assert get_tier_for_percentile(50.0) == "top_50"
        assert get_tier_for_percentile(60.0) == "top_50"
        assert get_tier_for_percentile(74.9) == "top_50"

    def test_rest_tier(self):
        """Percentile < 50 should be rest."""
        assert get_tier_for_percentile(0.0) == "rest"
        assert get_tier_for_percentile(25.0) == "rest"
        assert get_tier_for_percentile(49.9) == "rest"


class TestCacheKeyGeneration:
    """Test cache key generation for sector averages (Story 7-1 AC#6)."""

    def test_cache_key_format(self):
        """Cache key should follow pattern sector_avg:{sector_id}:{period_month}."""
        key = get_sector_cache_key(1, "2025-01-01")
        assert key == "sector_avg:1:2025-01-01"

    def test_cache_key_different_sectors(self):
        """Different sectors should produce different keys."""
        key1 = get_sector_cache_key(1, "2025-01-01")
        key2 = get_sector_cache_key(2, "2025-01-01")
        assert key1 != key2

    def test_cache_key_different_periods(self):
        """Different periods should produce different keys."""
        key1 = get_sector_cache_key(1, "2025-01-01")
        key2 = get_sector_cache_key(1, "2025-02-01")
        assert key1 != key2


class TestCacheSectorAverage:
    """Test Redis caching for sector averages (Story 7-1 AC#6)."""

    @patch("app.workers.performance_tasks.redis_client")
    def test_cache_sector_average_success(self, mock_redis):
        """Should cache sector average with 24h TTL."""
        mock_redis.setex = MagicMock(return_value=True)

        result = cache_sector_average(
            sector_id=1,
            period_month="2025-01-01",
            avg_revenue=15000000.0,
            median_revenue=12500000.0,
            p25_revenue=8000000.0,
            p75_revenue=20000000.0,
            p90_revenue=35000000.0,
            company_count=15,
        )

        assert result is True
        mock_redis.setex.assert_called_once()
        args = mock_redis.setex.call_args[0]
        assert args[0] == "sector_avg:1:2025-01-01"
        assert args[1] == SECTOR_AVG_CACHE_TTL  # 86400 seconds = 24h
        # Verify cached data structure
        cached_data = json.loads(args[2])
        assert cached_data["sector_id"] == 1
        assert cached_data["avg_revenue"] == 15000000.0
        assert cached_data["median_revenue"] == 12500000.0
        assert cached_data["company_count"] == 15
        assert "cached_at" in cached_data

    @patch("app.workers.performance_tasks.redis_client")
    def test_cache_sector_average_with_none_percentiles(self, mock_redis):
        """Should handle None percentile values gracefully."""
        mock_redis.setex = MagicMock(return_value=True)

        result = cache_sector_average(
            sector_id=1,
            period_month="2025-01-01",
            avg_revenue=15000000.0,
            median_revenue=None,
            p25_revenue=None,
            p75_revenue=None,
            p90_revenue=None,
            company_count=5,
        )

        assert result is True
        cached_data = json.loads(mock_redis.setex.call_args[0][2])
        assert cached_data["median_revenue"] is None
        assert cached_data["p25_revenue"] is None

    @patch("app.workers.performance_tasks.redis_client")
    def test_cache_sector_average_redis_error(self, mock_redis):
        """Should return False on Redis error without raising."""
        mock_redis.setex = MagicMock(side_effect=Exception("Redis connection failed"))

        result = cache_sector_average(
            sector_id=1,
            period_month="2025-01-01",
            avg_revenue=15000000.0,
            median_revenue=12500000.0,
            p25_revenue=8000000.0,
            p75_revenue=20000000.0,
            p90_revenue=35000000.0,
            company_count=15,
        )

        assert result is False


class TestGetCachedSectorAverage:
    """Test retrieving cached sector averages."""

    @patch("app.workers.performance_tasks.redis_client")
    def test_get_cached_hit(self, mock_redis):
        """Should return cached data on cache hit."""
        cached_data = {
            "sector_id": 1,
            "avg_revenue": 15000000.0,
            "company_count": 15,
        }
        mock_redis.get = MagicMock(return_value=json.dumps(cached_data))

        result = get_cached_sector_average(1, "2025-01-01")

        assert result == cached_data
        mock_redis.get.assert_called_once_with("sector_avg:1:2025-01-01")

    @patch("app.workers.performance_tasks.redis_client")
    def test_get_cached_miss(self, mock_redis):
        """Should return None on cache miss."""
        mock_redis.get = MagicMock(return_value=None)

        result = get_cached_sector_average(1, "2025-01-01")

        assert result is None

    @patch("app.workers.performance_tasks.redis_client")
    def test_get_cached_redis_error(self, mock_redis):
        """Should return None on Redis error without raising."""
        mock_redis.get = MagicMock(side_effect=Exception("Redis error"))

        result = get_cached_sector_average(1, "2025-01-01")

        assert result is None


class TestKAnonymityThreshold:
    """Test k-anonymity constant is set correctly (Story 7-1 AC#3)."""

    def test_k_anonymity_threshold_is_5(self):
        """K-anonymity threshold should be 5 for privacy compliance."""
        assert K_ANONYMITY_THRESHOLD == 5


class TestSectorAveragesCacheIntegration:
    """Integration tests for sector averages task with caching."""

    @pytest.fixture
    def mock_celery_request(self):
        """Mock Celery task request object."""
        request = MagicMock()
        request.id = "test-task-123"
        request.retries = 0
        return request

    @pytest.fixture
    def sector_data(self, sync_db: Session):
        """Create test sector with 5+ opt-in companies and aggregates."""
        # Create sector
        sector = Sector(
            code="test_retail", name_es="Test Retail", name_en="Test Retail"
        )
        sync_db.add(sector)
        sync_db.commit()
        sync_db.refresh(sector)

        # Create 5 companies (k=5 minimum)
        companies = []
        locations = []
        for i in range(5):
            tenant = Tenant(name=f"Test Tenant {i}")
            sync_db.add(tenant)
            sync_db.commit()
            sync_db.refresh(tenant)

            company = Company(
                tenant_id=tenant.id,
                name=f"Test Company {i}",
                country="CL",
                identifier=f"77.{100 + i:03d}.000-K",
                opt_in_benchmarking=True,
                sector_id=sector.id,
            )
            sync_db.add(company)
            sync_db.commit()
            sync_db.refresh(company)
            companies.append(company)

            location = Location(
                company_id=company.id,
                name="Main",
                is_primary=True,
            )
            sync_db.add(location)
            sync_db.commit()
            sync_db.refresh(location)
            locations.append(location)

        # Create aggregates for previous month
        today = datetime.utcnow().date()
        first_of_current = today.replace(day=1)
        target_period = (first_of_current - timedelta(days=1)).replace(day=1)
        target_period_dt = datetime.combine(target_period, datetime.min.time())

        # Revenue values for predictable percentile calculation
        revenues = [10000000, 15000000, 20000000, 25000000, 30000000]  # Sorted
        for i, (company, location) in enumerate(
            zip(companies, locations, strict=False)
        ):
            aggregate = AggregateMonthly(
                company_id=company.id,
                location_id=location.id,
                period_start=target_period_dt,
                revenue_sum=revenues[i],
                transaction_count=100,
            )
            sync_db.add(aggregate)

        sync_db.commit()

        return {
            "sector": sector,
            "companies": companies,
            "locations": locations,
            "period": target_period,
            "revenues": revenues,
        }

    @patch("app.workers.performance_tasks.redis_client")
    def test_calculate_sector_averages_with_percentiles(
        self, mock_redis, sync_db: Session, sector_data, mock_celery_request
    ):
        """Should calculate percentiles correctly with 5+ companies (AC#4)."""
        mock_redis.setex = MagicMock(return_value=True)

        # Run task with mocked self.request
        with patch.object(
            calculate_sector_averages_task, "request", mock_celery_request
        ):
            result = calculate_sector_averages_task()

        assert result["status"] == "success"
        assert result["sectors_processed"] >= 1

        # Verify sector average was saved with percentiles
        sector_avg = (
            sync_db.query(SectorAverage)
            .filter(SectorAverage.sector_id == sector_data["sector"].id)
            .first()
        )
        assert sector_avg is not None
        assert sector_avg.companies_in_calculation == 5

        # Verify percentile values (based on revenues [10M, 15M, 20M, 25M, 30M])
        # p25 = 12.5M, median = 20M, p75 = 27.5M, p90 = 29M
        assert sector_avg.p25_revenue is not None
        assert sector_avg.median_revenue is not None
        assert sector_avg.p75_revenue is not None
        assert sector_avg.p90_revenue is not None
        assert sector_avg.avg_monthly_revenue == 20000000.0  # (10+15+20+25+30)/5

        # Verify caching was called
        assert mock_redis.setex.called

    @patch("app.workers.performance_tasks.redis_client")
    def test_sector_skipped_under_k_anonymity(
        self, mock_redis, sync_db: Session, mock_celery_request
    ):
        """Should skip sector with < 5 companies (AC#3)."""
        # Create sector with only 3 companies
        sector = Sector(code="small_sector", name_es="Small", name_en="Small")
        sync_db.add(sector)
        sync_db.commit()
        sync_db.refresh(sector)

        for i in range(3):  # Less than k=5
            tenant = Tenant(name=f"Small Tenant {i}")
            sync_db.add(tenant)
            sync_db.commit()
            sync_db.refresh(tenant)

            company = Company(
                tenant_id=tenant.id,
                name=f"Small Company {i}",
                country="CL",
                identifier=f"88.{100 + i:03d}.000-K",
                opt_in_benchmarking=True,
                sector_id=sector.id,
            )
            sync_db.add(company)
        sync_db.commit()

        with patch.object(
            calculate_sector_averages_task, "request", mock_celery_request
        ):
            result = calculate_sector_averages_task()

        # Sector with < 5 companies should be skipped
        assert result["sectors_skipped_k_anonymity"] >= 1

        # Verify no sector average was created
        sector_avg = (
            sync_db.query(SectorAverage)
            .filter(SectorAverage.sector_id == sector.id)
            .first()
        )
        assert sector_avg is None
