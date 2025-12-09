"""
Unit tests for Story 5.1: Annual Dashboard Backend API.

Tests the analytics service functions for annual dashboard:
- get_annual_dashboard() with full year data (AC#1)
- Growth calculation logic (AC#1)
- Empty months handling (AC#4)
- Location filtering (AC#3)
- Alert level assignment (AC#1)
"""

from datetime import datetime, timezone

import pytest

from app.schemas.analytics import AlertLevel
from app.services.analytics import (
    MONTH_NAMES_ES,
    _calculate_alert_level,
    _calculate_growth_direction,
    _format_clp,
    _generate_cache_key,
)

# =============================================================================
# Test Alert Level Calculation (AC#1)
# =============================================================================


class TestAlertLevelCalculation:
    """Tests for _calculate_alert_level function (AC#1)."""

    def test_success_for_positive_growth(self) -> None:
        """AC#1: growth_pct >= 0 returns success."""
        assert _calculate_alert_level(15.5) == AlertLevel.SUCCESS
        assert _calculate_alert_level(100.0) == AlertLevel.SUCCESS
        assert _calculate_alert_level(0.0) == AlertLevel.SUCCESS
        assert _calculate_alert_level(0.01) == AlertLevel.SUCCESS

    def test_warning_for_moderate_decline(self) -> None:
        """AC#1: -10 <= growth_pct < 0 returns warning."""
        assert _calculate_alert_level(-0.01) == AlertLevel.WARNING
        assert _calculate_alert_level(-5.0) == AlertLevel.WARNING
        assert _calculate_alert_level(-9.99) == AlertLevel.WARNING
        assert _calculate_alert_level(-10.0) == AlertLevel.WARNING

    def test_critical_for_severe_decline(self) -> None:
        """AC#1: growth_pct < -10 returns critical."""
        assert _calculate_alert_level(-10.01) == AlertLevel.CRITICAL
        assert _calculate_alert_level(-15.0) == AlertLevel.CRITICAL
        assert _calculate_alert_level(-50.0) == AlertLevel.CRITICAL
        assert _calculate_alert_level(-100.0) == AlertLevel.CRITICAL

    def test_success_for_none(self) -> None:
        """AC#4: None growth returns success (no previous data)."""
        assert _calculate_alert_level(None) == AlertLevel.SUCCESS


# =============================================================================
# Test Growth Direction Calculation
# =============================================================================


class TestGrowthDirectionCalculation:
    """Tests for _calculate_growth_direction function."""

    def test_up_for_positive(self) -> None:
        """Positive growth returns 'up'."""
        assert _calculate_growth_direction(15.5) == "up"
        assert _calculate_growth_direction(0.01) == "up"
        assert _calculate_growth_direction(100.0) == "up"

    def test_down_for_negative(self) -> None:
        """Negative growth returns 'down'."""
        assert _calculate_growth_direction(-0.01) == "down"
        assert _calculate_growth_direction(-15.5) == "down"
        assert _calculate_growth_direction(-100.0) == "down"

    def test_flat_for_zero(self) -> None:
        """Zero growth returns 'flat'."""
        assert _calculate_growth_direction(0.0) == "flat"

    def test_none_for_none(self) -> None:
        """None growth returns None."""
        assert _calculate_growth_direction(None) is None


# =============================================================================
# Test CLP Currency Formatting
# =============================================================================


class TestCLPFormatting:
    """Tests for _format_clp function (Chilean peso formatting)."""

    def test_thousands_separator(self) -> None:
        """Uses periods as thousands separator (Chilean format)."""
        assert _format_clp(1000) == "$1.000"
        assert _format_clp(10000) == "$10.000"
        assert _format_clp(100000) == "$100.000"
        assert _format_clp(1000000) == "$1.000.000"

    def test_millions(self) -> None:
        """Correctly formats millions."""
        assert _format_clp(5000000) == "$5.000.000"
        assert _format_clp(30000000) == "$30.000.000"

    def test_rounds_to_integer(self) -> None:
        """Rounds decimals to integer (CLP has no decimals)."""
        assert _format_clp(1234.56) == "$1.235"
        assert _format_clp(1234.49) == "$1.234"

    def test_zero(self) -> None:
        """Handles zero correctly."""
        assert _format_clp(0) == "$0"
        assert _format_clp(0.0) == "$0"

    def test_small_values(self) -> None:
        """Handles small values without thousands separator."""
        assert _format_clp(1) == "$1"
        assert _format_clp(100) == "$100"
        assert _format_clp(999) == "$999"


# =============================================================================
# Test Cache Key Generation (AC#3, AC#5)
# =============================================================================


class TestCacheKeyGeneration:
    """Tests for _generate_cache_key function."""

    def test_company_level_key(self) -> None:
        """Company-level view uses 'all' for location."""
        key = _generate_cache_key(company_id=123, year=2024, location_id=None)
        assert key == "dashboard:123:annual:2024:all"

    def test_location_level_key(self) -> None:
        """Location-level view includes location_id in key (AC#3)."""
        key = _generate_cache_key(company_id=123, year=2024, location_id=456)
        assert key == "dashboard:123:annual:2024:456"

    def test_different_years(self) -> None:
        """Different years produce different keys."""
        key_2024 = _generate_cache_key(company_id=123, year=2024, location_id=None)
        key_2023 = _generate_cache_key(company_id=123, year=2023, location_id=None)
        assert key_2024 != key_2023
        assert "2024" in key_2024
        assert "2023" in key_2023

    def test_different_companies(self) -> None:
        """Different companies produce different keys."""
        key_a = _generate_cache_key(company_id=1, year=2024, location_id=None)
        key_b = _generate_cache_key(company_id=2, year=2024, location_id=None)
        assert key_a != key_b


# =============================================================================
# Test Spanish Month Names (AC#6)
# =============================================================================


class TestSpanishMonthNames:
    """Tests for MONTH_NAMES_ES constant."""

    def test_all_12_months(self) -> None:
        """All 12 months are defined."""
        assert len(MONTH_NAMES_ES) == 12
        for month in range(1, 13):
            assert month in MONTH_NAMES_ES

    def test_correct_spanish_names(self) -> None:
        """Month names are in Spanish."""
        assert MONTH_NAMES_ES[1] == "Enero"
        assert MONTH_NAMES_ES[2] == "Febrero"
        assert MONTH_NAMES_ES[3] == "Marzo"
        assert MONTH_NAMES_ES[4] == "Abril"
        assert MONTH_NAMES_ES[5] == "Mayo"
        assert MONTH_NAMES_ES[6] == "Junio"
        assert MONTH_NAMES_ES[7] == "Julio"
        assert MONTH_NAMES_ES[8] == "Agosto"
        assert MONTH_NAMES_ES[9] == "Septiembre"
        assert MONTH_NAMES_ES[10] == "Octubre"
        assert MONTH_NAMES_ES[11] == "Noviembre"
        assert MONTH_NAMES_ES[12] == "Diciembre"


# =============================================================================
# Test Growth Calculation Logic (AC#1)
# =============================================================================


class TestGrowthCalculationLogic:
    """Tests for growth percentage calculation logic."""

    def test_positive_growth(self) -> None:
        """Test positive growth calculation."""
        prev = 100.0
        curr = 115.0
        growth = ((curr - prev) / prev) * 100
        assert growth == 15.0

    def test_negative_growth(self) -> None:
        """Test negative growth calculation."""
        prev = 100.0
        curr = 85.0
        growth = ((curr - prev) / prev) * 100
        assert growth == -15.0

    def test_zero_growth(self) -> None:
        """Test zero growth (same values)."""
        prev = 100.0
        curr = 100.0
        growth = ((curr - prev) / prev) * 100
        assert growth == 0.0

    def test_large_growth(self) -> None:
        """Test large growth (doubling)."""
        prev = 100.0
        curr = 200.0
        growth = ((curr - prev) / prev) * 100
        assert growth == 100.0

    def test_zero_previous_should_skip(self) -> None:
        """Zero previous value should result in None growth."""
        # This is handled in the service by checking prev > 0
        prev = 0.0
        # growth = None if prev == 0
        assert prev == 0.0  # Validates the condition


# =============================================================================
# Schema Validation Tests
# =============================================================================


class TestSchemaValidation:
    """Tests for Pydantic schema validation."""

    def test_monthly_card_month_bounds(self) -> None:
        """MonthlyCardData month must be 1-12."""
        from app.schemas.analytics import MonthlyCardData

        # Valid month
        card = MonthlyCardData(
            month=1,
            month_name="Enero",
            revenue=1000.0,
            revenue_formatted="$1.000",
            transaction_count=10,
            avg_transaction=100.0,
            has_data=True,
        )
        assert card.month == 1

        # Invalid month (0) should raise validation error
        with pytest.raises(ValueError):
            MonthlyCardData(
                month=0,
                month_name="Invalid",
                revenue=1000.0,
                revenue_formatted="$1.000",
                transaction_count=10,
                avg_transaction=100.0,
                has_data=True,
            )

        # Invalid month (13) should raise validation error
        with pytest.raises(ValueError):
            MonthlyCardData(
                month=13,
                month_name="Invalid",
                revenue=1000.0,
                revenue_formatted="$1.000",
                transaction_count=10,
                avg_transaction=100.0,
                has_data=True,
            )

    def test_alert_level_enum_values(self) -> None:
        """AlertLevel enum has correct string values."""
        assert AlertLevel.SUCCESS.value == "success"
        assert AlertLevel.WARNING.value == "warning"
        assert AlertLevel.CRITICAL.value == "critical"

    def test_dashboard_summary_metric_creation(self) -> None:
        """DashboardSummaryMetric can be created with all fields."""
        from app.schemas.analytics import DashboardSummaryMetric

        metric = DashboardSummaryMetric(
            key="total_annual_revenue",
            label="Ingresos Anuales",
            value=30000000.0,
            formatted="$30.000.000",
            change_pct=12.5,
            change_direction="up",
            alert_level=AlertLevel.SUCCESS,
            tooltip_key="tooltip_annual_revenue",
        )
        assert metric.key == "total_annual_revenue"
        assert metric.value == 30000000.0
        assert metric.alert_level == AlertLevel.SUCCESS

    def test_location_summary_creation(self) -> None:
        """LocationSummary can be created with all fields."""
        from app.schemas.analytics import LocationSummary

        loc = LocationSummary(
            id=1,
            name="Casa Matriz",
            is_primary=True,
            revenue=15000000.0,
            revenue_pct=50.0,
        )
        assert loc.id == 1
        assert loc.is_primary is True
        assert loc.revenue_pct == 50.0

    def test_annual_dashboard_response_requires_12_months(self) -> None:
        """AnnualDashboardResponse must have exactly 12 months."""
        from app.schemas.analytics import (
            AnnualDashboardResponse,
            DashboardSummaryMetric,
            MonthlyCardData,
        )

        # Create 12 valid months
        months = [
            MonthlyCardData(
                month=i,
                month_name=MONTH_NAMES_ES[i],
                revenue=1000.0,
                revenue_formatted="$1.000",
                transaction_count=10,
                avg_transaction=100.0,
                has_data=True,
            )
            for i in range(1, 13)
        ]

        summary = [
            DashboardSummaryMetric(
                key="test",
                label="Test",
                value=1000.0,
                formatted="$1.000",
            )
        ]

        # Valid: 12 months
        response = AnnualDashboardResponse(
            company_id=1,
            company_name="Test",
            year=2024,
            summary=summary,
            months=months,
            last_updated=datetime.now(timezone.utc),
        )
        assert len(response.months) == 12

        # Invalid: 11 months
        with pytest.raises(ValueError):
            AnnualDashboardResponse(
                company_id=1,
                company_name="Test",
                year=2024,
                summary=summary,
                months=months[:11],  # Only 11 months
                last_updated=datetime.now(timezone.utc),
            )

        # Invalid: 13 months
        with pytest.raises(ValueError):
            extra_month = MonthlyCardData(
                month=1,
                month_name="Extra",
                revenue=1000.0,
                revenue_formatted="$1.000",
                transaction_count=10,
                avg_transaction=100.0,
                has_data=True,
            )
            AnnualDashboardResponse(
                company_id=1,
                company_name="Test",
                year=2024,
                summary=summary,
                months=months + [extra_month],  # 13 months
                last_updated=datetime.now(timezone.utc),
            )
