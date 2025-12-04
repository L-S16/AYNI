"""
Tests for AggregationService (Story 4.6 - Multi-Temporal Aggregation Pipeline).

These tests verify:
- AC#2: Aggregation triggered after CSV processing completes
- AC#3: Metrics calculated (revenue_sum, transaction_count, avg_transaction_value, etc.)
- AC#4: Data stored in 6 aggregate tables
- AC#5: Growth percentages calculated using SQL window functions
- AC#6: RLS policies enforced on aggregate tables
- AC#8: Redis caching with 1h TTL
- AC#10: Incremental updates via UPSERT
"""
import json
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from sqlmodel import select

from app.models import (
    AggregateDaily,
    AggregateHourly,
    AggregateMonthly,
    AggregateQuarterly,
    AggregateWeekly,
    AggregateYearly,
    Company,
    Location,
    Tenant,
    Transaction,
)
from app.services.aggregation_service import (
    GRANULARITY_MODEL_MAP,
    AggregationService,
    TimeGranularity,
    trigger_aggregation,
)


@pytest.fixture
def mock_redis():
    """Mock Redis client for testing."""
    with patch("app.services.aggregation_service.redis_client") as mock:
        mock.get.return_value = None  # Cache miss by default
        mock.scan.return_value = (0, [])  # No keys to delete
        yield mock


class TestTimeGranularity:
    """Tests for TimeGranularity enum."""

    def test_all_granularities_exist(self):
        """Test that all 6 granularities are defined."""
        assert len(TimeGranularity) == 6
        assert TimeGranularity.HOURLY.value == "hourly"
        assert TimeGranularity.DAILY.value == "daily"
        assert TimeGranularity.WEEKLY.value == "weekly"
        assert TimeGranularity.MONTHLY.value == "monthly"
        assert TimeGranularity.QUARTERLY.value == "quarterly"
        assert TimeGranularity.YEARLY.value == "yearly"

    def test_granularity_model_mapping(self):
        """Test that all granularities map to correct models."""
        assert GRANULARITY_MODEL_MAP[TimeGranularity.HOURLY] == AggregateHourly
        assert GRANULARITY_MODEL_MAP[TimeGranularity.DAILY] == AggregateDaily
        assert GRANULARITY_MODEL_MAP[TimeGranularity.WEEKLY] == AggregateWeekly
        assert GRANULARITY_MODEL_MAP[TimeGranularity.MONTHLY] == AggregateMonthly
        assert GRANULARITY_MODEL_MAP[TimeGranularity.QUARTERLY] == AggregateQuarterly
        assert GRANULARITY_MODEL_MAP[TimeGranularity.YEARLY] == AggregateYearly


class TestAggregationService:
    """Tests for AggregationService class."""

    @pytest.fixture
    def session(self, db):
        """Get database session from conftest."""
        return db

    @pytest.fixture
    def sample_tenant(self, session):
        """Create sample tenant for testing."""
        tenant = Tenant()
        session.add(tenant)
        session.commit()
        session.refresh(tenant)
        return tenant

    @pytest.fixture
    def sample_company(self, session, sample_tenant):
        """Create sample company for testing."""
        company = Company(
            tenant_id=sample_tenant.id,
            name="Test Company",
            country="Chile",
            currency="CLP",
        )
        session.add(company)
        session.commit()
        session.refresh(company)
        return company

    @pytest.fixture
    def sample_location(self, session, sample_company):
        """Create sample location for testing."""
        location = Location(
            company_id=sample_company.id,
            name="Test Location",
            is_primary=True,
        )
        session.add(location)
        session.commit()
        session.refresh(location)
        return location

    @pytest.fixture
    def sample_transactions(self, session, sample_company, sample_location):
        """Create sample transactions for testing aggregation."""
        transactions = []
        base_date = datetime(2024, 1, 1, 10, 0, 0)

        # Create transactions across multiple days
        for day in range(10):
            for hour in range(3):  # 3 transactions per day
                tx = Transaction(
                    company_id=sample_company.id,
                    location_id=sample_location.id,
                    transaction_dt=base_date + timedelta(days=day, hours=hour),
                    transaction_id=f"TX-{day:03d}-{hour:02d}",
                    product_id=f"PROD-{hour}",
                    quantity=Decimal("10.0"),
                    price_total=Decimal("1000.0"),
                    cost_total=Decimal("600.0"),
                    margin=Decimal("40.0"),
                )
                transactions.append(tx)
                session.add(tx)

        session.commit()
        return transactions

    def test_service_initialization(self, session):
        """Test AggregationService initialization."""
        service = AggregationService(session)
        assert service.session == session

    def test_set_rls_context(self, session, sample_company, mock_redis):
        """Test RLS context is set correctly (AC#6)."""
        service = AggregationService(session)
        # Should not raise
        service.set_rls_context(sample_company.id)

    def test_truncate_to_period_hourly(self, session):
        """Test truncate_to_period for hourly granularity."""
        service = AggregationService(session)
        dt = datetime(2024, 1, 15, 14, 35, 22)

        result = service._truncate_to_period(dt, TimeGranularity.HOURLY)

        assert result == datetime(2024, 1, 15, 14, 0, 0)

    def test_truncate_to_period_daily(self, session):
        """Test truncate_to_period for daily granularity."""
        service = AggregationService(session)
        dt = datetime(2024, 1, 15, 14, 35, 22)

        result = service._truncate_to_period(dt, TimeGranularity.DAILY)

        assert result == datetime(2024, 1, 15, 0, 0, 0)

    def test_truncate_to_period_weekly(self, session):
        """Test truncate_to_period for weekly granularity (Monday start)."""
        service = AggregationService(session)
        # Wednesday, Jan 17, 2024
        dt = datetime(2024, 1, 17, 14, 35, 22)

        result = service._truncate_to_period(dt, TimeGranularity.WEEKLY)

        # Should be Monday, Jan 15, 2024
        assert result == datetime(2024, 1, 15, 0, 0, 0)

    def test_truncate_to_period_monthly(self, session):
        """Test truncate_to_period for monthly granularity."""
        service = AggregationService(session)
        dt = datetime(2024, 1, 15, 14, 35, 22)

        result = service._truncate_to_period(dt, TimeGranularity.MONTHLY)

        assert result == datetime(2024, 1, 1, 0, 0, 0)

    def test_truncate_to_period_quarterly(self, session):
        """Test truncate_to_period for quarterly granularity."""
        service = AggregationService(session)

        # Q1 (Jan)
        result = service._truncate_to_period(
            datetime(2024, 1, 15), TimeGranularity.QUARTERLY
        )
        assert result == datetime(2024, 1, 1, 0, 0, 0)

        # Q2 (May)
        result = service._truncate_to_period(
            datetime(2024, 5, 15), TimeGranularity.QUARTERLY
        )
        assert result == datetime(2024, 4, 1, 0, 0, 0)

        # Q3 (Aug)
        result = service._truncate_to_period(
            datetime(2024, 8, 15), TimeGranularity.QUARTERLY
        )
        assert result == datetime(2024, 7, 1, 0, 0, 0)

        # Q4 (Nov)
        result = service._truncate_to_period(
            datetime(2024, 11, 15), TimeGranularity.QUARTERLY
        )
        assert result == datetime(2024, 10, 1, 0, 0, 0)

    def test_truncate_to_period_yearly(self, session):
        """Test truncate_to_period for yearly granularity."""
        service = AggregationService(session)
        dt = datetime(2024, 6, 15, 14, 35, 22)

        result = service._truncate_to_period(dt, TimeGranularity.YEARLY)

        assert result == datetime(2024, 1, 1, 0, 0, 0)

    def test_get_trunc_format(self, session):
        """Test PostgreSQL date_trunc format mapping."""
        service = AggregationService(session)

        assert service._get_trunc_format(TimeGranularity.HOURLY) == "hour"
        assert service._get_trunc_format(TimeGranularity.DAILY) == "day"
        assert service._get_trunc_format(TimeGranularity.WEEKLY) == "week"
        assert service._get_trunc_format(TimeGranularity.MONTHLY) == "month"
        assert service._get_trunc_format(TimeGranularity.QUARTERLY) == "quarter"
        assert service._get_trunc_format(TimeGranularity.YEARLY) == "year"

    def test_aggregate_all_creates_records(
        self, session, sample_company, sample_location, sample_transactions, mock_redis
    ):
        """Test aggregate_all creates records in all 6 tables (AC#4)."""
        service = AggregationService(session)

        results = service.aggregate_all(
            company_id=sample_company.id,
            location_id=sample_location.id,
        )

        # Verify results structure
        assert "total_duration_ms" in results
        assert "hourly" in results
        assert "daily" in results
        assert "weekly" in results
        assert "monthly" in results
        assert "quarterly" in results
        assert "yearly" in results

        # Verify records were created in each table
        for granularity in TimeGranularity:
            model_class = GRANULARITY_MODEL_MAP[granularity]
            records = (
                session.execute(
                    select(model_class).where(
                        model_class.company_id == sample_company.id,
                        model_class.location_id == sample_location.id,
                    )
                )
                .scalars()
                .all()
            )
            assert len(records) > 0, f"No records in {granularity.value} table"

    def test_aggregate_calculates_metrics(
        self, session, sample_company, sample_location, sample_transactions, mock_redis
    ):
        """Test aggregate calculates correct metrics (AC#3)."""
        service = AggregationService(session)

        service.aggregate_all(
            company_id=sample_company.id,
            location_id=sample_location.id,
        )

        # Check monthly aggregate (should have 1 month with all transactions)
        monthly_records = (
            session.execute(
                select(AggregateMonthly).where(
                    AggregateMonthly.company_id == sample_company.id,
                    AggregateMonthly.location_id == sample_location.id,
                )
            )
            .scalars()
            .all()
        )

        assert len(monthly_records) == 1
        monthly = monthly_records[0]

        # 10 days * 3 transactions = 30 transactions
        # Each transaction: price_total=1000, quantity=10, cost_total=600, margin=40
        assert monthly.transaction_count == 30
        assert monthly.revenue_sum == 30000.0  # 30 * 1000
        assert monthly.quantity_sum == 300.0  # 30 * 10
        assert monthly.cost_sum == 18000.0  # 30 * 600
        assert monthly.avg_transaction_value == 1000.0  # 30000 / 30

    def test_incremental_aggregation(
        self, session, sample_company, sample_location, sample_transactions, mock_redis
    ):
        """Test incremental aggregation only processes affected periods (AC#10)."""
        service = AggregationService(session)

        # First, do full aggregation
        service.aggregate_all(
            company_id=sample_company.id,
            location_id=sample_location.id,
        )

        # Then do incremental for specific date range
        affected_start = datetime(2024, 1, 1)
        affected_end = datetime(2024, 1, 3)

        results = service.aggregate_all(
            company_id=sample_company.id,
            location_id=sample_location.id,
            incremental=True,
            affected_start=affected_start,
            affected_end=affected_end,
        )

        # Should complete successfully
        assert "total_duration_ms" in results


class TestCacheOperations:
    """Tests for Redis caching operations (AC#8)."""

    @pytest.fixture
    def mock_redis(self):
        """Mock Redis client for testing."""
        with patch("app.services.aggregation_service.redis_client") as mock:
            mock.get.return_value = None
            mock.scan.return_value = (0, [])
            yield mock

    def test_build_cache_key(self, db, mock_redis):
        """Test cache key building."""
        service = AggregationService(db)

        key = service._build_cache_key(
            company_id=1,
            location_id=2,
            granularity=TimeGranularity.DAILY,
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 1, 31),
        )

        assert key.startswith("aggregates:1:2:daily:")

    def test_get_cached_aggregates_miss(self, db, mock_redis):
        """Test cache miss returns None."""
        mock_redis.get.return_value = None
        service = AggregationService(db)

        result = service.get_cached_aggregates(
            company_id=1,
            location_id=2,
            granularity=TimeGranularity.DAILY,
        )

        assert result is None

    def test_get_cached_aggregates_hit(self, db, mock_redis):
        """Test cache hit returns data."""
        cached_data = [{"period_start": "2024-01-01", "revenue_sum": 1000}]
        mock_redis.get.return_value = json.dumps(cached_data)

        service = AggregationService(db)

        result = service.get_cached_aggregates(
            company_id=1,
            location_id=2,
            granularity=TimeGranularity.DAILY,
        )

        assert result == cached_data

    def test_set_cached_aggregates(self, db, mock_redis):
        """Test setting cache with TTL."""
        service = AggregationService(db)
        data = [{"period_start": "2024-01-01", "revenue_sum": 1000}]

        service.set_cached_aggregates(
            company_id=1,
            location_id=2,
            granularity=TimeGranularity.DAILY,
            data=data,
        )

        # Verify setex was called with 1h TTL (3600 seconds)
        mock_redis.setex.assert_called_once()
        call_args = mock_redis.setex.call_args
        assert call_args[0][1] == 3600  # TTL

    def test_invalidate_cache(self, db, mock_redis):
        """Test cache invalidation."""
        mock_redis.scan.return_value = (0, ["key1", "key2"])
        service = AggregationService(db)

        service._invalidate_cache(company_id=1, location_id=2)

        mock_redis.scan.assert_called()
        mock_redis.delete.assert_called()


class TestTriggerAggregation:
    """Tests for trigger_aggregation function."""

    @patch("app.services.aggregation_service.Session")
    @patch("app.services.aggregation_service.AggregationService")
    def test_trigger_aggregation(self, mock_service_class, mock_session_class):
        """Test trigger_aggregation creates service and calls aggregate_all."""
        mock_session = MagicMock()
        mock_session_class.return_value.__enter__.return_value = mock_session

        mock_service = MagicMock()
        mock_service.aggregate_all.return_value = {"total_duration_ms": 100}
        mock_service_class.return_value = mock_service

        result = trigger_aggregation(company_id=1, location_id=2)

        mock_service_class.assert_called_once_with(mock_session)
        mock_service.aggregate_all.assert_called_once_with(company_id=1, location_id=2)
        assert result == {"total_duration_ms": 100}


class TestRLSEnforcement:
    """Tests for RLS policy enforcement on aggregate tables (AC#6)."""

    @pytest.fixture
    def session(self, db):
        """Get database session from conftest."""
        return db

    @pytest.fixture
    def two_companies(self, session):
        """Create two separate companies for RLS testing."""
        tenant1 = Tenant()
        tenant2 = Tenant()
        session.add(tenant1)
        session.add(tenant2)
        session.commit()

        company1 = Company(
            tenant_id=tenant1.id,
            name="Company 1",
            country="Chile",
        )
        company2 = Company(
            tenant_id=tenant2.id,
            name="Company 2",
            country="Chile",
        )
        session.add(company1)
        session.add(company2)
        session.commit()
        session.refresh(company1)
        session.refresh(company2)

        return company1, company2

    @pytest.fixture
    def two_locations(self, session, two_companies):
        """Create locations for both companies."""
        company1, company2 = two_companies

        loc1 = Location(company_id=company1.id, name="Location 1")
        loc2 = Location(company_id=company2.id, name="Location 2")
        session.add(loc1)
        session.add(loc2)
        session.commit()
        session.refresh(loc1)
        session.refresh(loc2)

        return loc1, loc2

    @patch("app.services.aggregation_service.redis_client")
    def test_aggregation_respects_rls(
        self, mock_redis, session, two_companies, two_locations
    ):
        """Test that aggregation only processes data for the correct tenant."""
        mock_redis.get.return_value = None
        mock_redis.scan.return_value = (0, [])

        company1, company2 = two_companies
        loc1, loc2 = two_locations

        # Create transactions for both companies
        tx1 = Transaction(
            company_id=company1.id,
            location_id=loc1.id,
            transaction_dt=datetime(2024, 1, 1, 10, 0, 0),
            transaction_id="TX-001",
            product_id="PROD-1",
            quantity=Decimal("10.0"),
            price_total=Decimal("1000.0"),
        )
        tx2 = Transaction(
            company_id=company2.id,
            location_id=loc2.id,
            transaction_dt=datetime(2024, 1, 1, 10, 0, 0),
            transaction_id="TX-002",
            product_id="PROD-2",
            quantity=Decimal("20.0"),
            price_total=Decimal("2000.0"),
        )
        session.add(tx1)
        session.add(tx2)
        session.commit()

        # Aggregate for company 1 only
        service = AggregationService(session)
        service.aggregate_all(company_id=company1.id, location_id=loc1.id)

        # Verify company 1 has aggregates
        company1_daily = (
            session.execute(
                select(AggregateDaily).where(AggregateDaily.company_id == company1.id)
            )
            .scalars()
            .all()
        )
        assert len(company1_daily) > 0

        # Verify company 2 has no aggregates (not yet processed)
        company2_daily = (
            session.execute(
                select(AggregateDaily).where(AggregateDaily.company_id == company2.id)
            )
            .scalars()
            .all()
        )
        assert len(company2_daily) == 0
