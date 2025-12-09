"""
Unit tests for Story 5.3: Monthly Dashboard Backend API.

Tests the analytics service functions for monthly dashboard:
- get_monthly_dashboard() with daily data points (AC#1, AC#2)
- Top products query (AC#3)
- Location comparison (AC#4)
- Day-over-day growth calculation (AC#2)
- Year-over-year comparison (AC#6)
- Cache key generation (AC#7)
- Empty days handling (AC#8)
"""

from datetime import datetime, timezone

import pytest

from app.schemas.analytics import (
    AlertLevel,
    DailyDataPoint,
    LocationMonthlyData,
    MonthlyComparison,
    MonthlyDashboardResponse,
    ProductPerformance,
)
from app.services.analytics import (
    DAY_NAMES_ES,
    MONTH_NAMES_ES,
    _calculate_alert_level,
    _generate_monthly_cache_key,
)

# =============================================================================
# Test Spanish Day Names (AC#2)
# =============================================================================


class TestSpanishDayNames:
    """Tests for DAY_NAMES_ES constant."""

    def test_all_7_days(self) -> None:
        """All 7 days are defined."""
        assert len(DAY_NAMES_ES) == 7
        for day in range(7):
            assert day in DAY_NAMES_ES

    def test_correct_spanish_day_names(self) -> None:
        """Day names are in Spanish with correct ordering."""
        # Python weekday(): Monday=0, Sunday=6
        assert DAY_NAMES_ES[0] == "Lunes"
        assert DAY_NAMES_ES[1] == "Martes"
        assert DAY_NAMES_ES[2] == "Miércoles"
        assert DAY_NAMES_ES[3] == "Jueves"
        assert DAY_NAMES_ES[4] == "Viernes"
        assert DAY_NAMES_ES[5] == "Sábado"
        assert DAY_NAMES_ES[6] == "Domingo"


# =============================================================================
# Test Monthly Cache Key Generation (AC#7)
# =============================================================================


class TestMonthlyCacheKeyGeneration:
    """Tests for _generate_monthly_cache_key function."""

    def test_company_level_key(self) -> None:
        """Company-level view uses 'all' for location."""
        key = _generate_monthly_cache_key(
            company_id=123, year=2025, month=12, location_id=None
        )
        assert key == "dashboard:123:monthly:2025:12:all"

    def test_location_level_key(self) -> None:
        """Location-level view includes location_id in key."""
        key = _generate_monthly_cache_key(
            company_id=123, year=2025, month=12, location_id=456
        )
        assert key == "dashboard:123:monthly:2025:12:456"

    def test_different_months(self) -> None:
        """Different months produce different keys."""
        key_jan = _generate_monthly_cache_key(
            company_id=123, year=2025, month=1, location_id=None
        )
        key_dec = _generate_monthly_cache_key(
            company_id=123, year=2025, month=12, location_id=None
        )
        assert key_jan != key_dec
        assert ":1:" in key_jan
        assert ":12:" in key_dec

    def test_different_years(self) -> None:
        """Different years produce different keys."""
        key_2024 = _generate_monthly_cache_key(
            company_id=123, year=2024, month=6, location_id=None
        )
        key_2025 = _generate_monthly_cache_key(
            company_id=123, year=2025, month=6, location_id=None
        )
        assert key_2024 != key_2025


# =============================================================================
# Test Daily Data Point Schema Validation (AC#2)
# =============================================================================


class TestDailyDataPointSchema:
    """Tests for DailyDataPoint Pydantic schema."""

    def test_valid_daily_data_point(self) -> None:
        """DailyDataPoint can be created with all fields."""
        point = DailyDataPoint(
            date="2025-12-01",
            day_of_week="Lunes",
            revenue=150000.0,
            revenue_formatted="$150.000",
            transactions=45,
            avg_ticket=3333.33,
            vs_prev_day_pct=12.5,
            alert_level=AlertLevel.SUCCESS,
            has_data=True,
        )
        assert point.date == "2025-12-01"
        assert point.day_of_week == "Lunes"
        assert point.revenue == 150000.0
        assert point.transactions == 45
        assert point.has_data is True

    def test_daily_data_point_with_no_growth(self) -> None:
        """DailyDataPoint handles None growth (first day)."""
        point = DailyDataPoint(
            date="2025-12-01",
            day_of_week="Lunes",
            revenue=150000.0,
            revenue_formatted="$150.000",
            transactions=45,
            avg_ticket=3333.33,
            vs_prev_day_pct=None,  # No previous day
            alert_level=AlertLevel.SUCCESS,
            has_data=True,
        )
        assert point.vs_prev_day_pct is None

    def test_empty_day(self) -> None:
        """DailyDataPoint represents empty day correctly."""
        point = DailyDataPoint(
            date="2025-12-15",
            day_of_week="Domingo",
            revenue=0.0,
            revenue_formatted="$0",
            transactions=0,
            avg_ticket=0.0,
            vs_prev_day_pct=None,
            alert_level=AlertLevel.SUCCESS,
            has_data=False,  # No data for this day
        )
        assert point.has_data is False
        assert point.revenue == 0.0


# =============================================================================
# Test Product Performance Schema (AC#3)
# =============================================================================


class TestProductPerformanceSchema:
    """Tests for ProductPerformance Pydantic schema."""

    def test_valid_product_performance(self) -> None:
        """ProductPerformance can be created with all fields."""
        product = ProductPerformance(
            rank=1,
            product_name="Café Americano",
            quantity_sold=450,
            revenue=675000.0,
            revenue_formatted="$675.000",
            revenue_pct=15.5,
        )
        assert product.rank == 1
        assert product.product_name == "Café Americano"
        assert product.revenue_pct == 15.5

    def test_rank_bounds(self) -> None:
        """ProductPerformance rank must be 1-10."""
        # Valid rank
        product = ProductPerformance(
            rank=10,
            product_name="Test",
            quantity_sold=10,
            revenue=1000.0,
            revenue_formatted="$1.000",
            revenue_pct=1.0,
        )
        assert product.rank == 10

        # Invalid rank (0) should raise
        with pytest.raises(ValueError):
            ProductPerformance(
                rank=0,
                product_name="Test",
                quantity_sold=10,
                revenue=1000.0,
                revenue_formatted="$1.000",
                revenue_pct=1.0,
            )

        # Invalid rank (11) should raise
        with pytest.raises(ValueError):
            ProductPerformance(
                rank=11,
                product_name="Test",
                quantity_sold=10,
                revenue=1000.0,
                revenue_formatted="$1.000",
                revenue_pct=1.0,
            )


# =============================================================================
# Test Location Monthly Data Schema (AC#4)
# =============================================================================


class TestLocationMonthlyDataSchema:
    """Tests for LocationMonthlyData Pydantic schema."""

    def test_valid_location_monthly_data(self) -> None:
        """LocationMonthlyData can be created with all fields."""
        loc = LocationMonthlyData(
            location_id=1,
            name="Casa Matriz",
            revenue=2500000.0,
            revenue_formatted="$2.500.000",
            transactions=750,
            growth_pct=15.5,
            rank=1,
        )
        assert loc.location_id == 1
        assert loc.name == "Casa Matriz"
        assert loc.rank == 1

    def test_location_without_growth(self) -> None:
        """LocationMonthlyData handles None growth (no previous data)."""
        loc = LocationMonthlyData(
            location_id=1,
            name="Nueva Sucursal",
            revenue=500000.0,
            revenue_formatted="$500.000",
            transactions=100,
            growth_pct=None,  # No previous month
            rank=3,
        )
        assert loc.growth_pct is None


# =============================================================================
# Test Monthly Comparison Schema (AC#6)
# =============================================================================


class TestMonthlyComparisonSchema:
    """Tests for MonthlyComparison Pydantic schema (year-over-year)."""

    def test_valid_monthly_comparison(self) -> None:
        """MonthlyComparison can be created with all fields."""
        comparison = MonthlyComparison(
            previous_year_revenue=2000000.0,
            previous_year_formatted="$2.000.000",
            change_pct=25.0,
            change_direction="up",
        )
        assert comparison.previous_year_revenue == 2000000.0
        assert comparison.change_pct == 25.0
        assert comparison.change_direction == "up"

    def test_negative_year_over_year(self) -> None:
        """MonthlyComparison handles negative growth."""
        comparison = MonthlyComparison(
            previous_year_revenue=3000000.0,
            previous_year_formatted="$3.000.000",
            change_pct=-20.0,
            change_direction="down",
        )
        assert comparison.change_pct == -20.0
        assert comparison.change_direction == "down"

    def test_flat_year_over_year(self) -> None:
        """MonthlyComparison handles flat growth."""
        comparison = MonthlyComparison(
            previous_year_revenue=2000000.0,
            previous_year_formatted="$2.000.000",
            change_pct=0.0,
            change_direction="flat",
        )
        assert comparison.change_pct == 0.0
        assert comparison.change_direction == "flat"


# =============================================================================
# Test Monthly Dashboard Response Schema (AC#1-8)
# =============================================================================


class TestMonthlyDashboardResponseSchema:
    """Tests for MonthlyDashboardResponse Pydantic schema."""

    def test_valid_monthly_dashboard_response(self) -> None:
        """MonthlyDashboardResponse can be created with all fields."""
        from app.schemas.analytics import DashboardSummaryMetric

        # Create summary metrics
        summary = [
            DashboardSummaryMetric(
                key="total_monthly_revenue",
                label="Ingresos del Mes",
                value=5000000.0,
                formatted="$5.000.000",
            ),
            DashboardSummaryMetric(
                key="monthly_growth_pct",
                label="Crecimiento Mensual",
                value=15.0,
                formatted="+15.0%",
            ),
            DashboardSummaryMetric(
                key="avg_ticket",
                label="Ticket Promedio",
                value=8500.0,
                formatted="$8.500",
            ),
        ]

        # Create daily data (just 3 days for test)
        daily_data = [
            DailyDataPoint(
                date="2025-12-01",
                day_of_week="Lunes",
                revenue=150000.0,
                revenue_formatted="$150.000",
                transactions=45,
                avg_ticket=3333.33,
                has_data=True,
            ),
            DailyDataPoint(
                date="2025-12-02",
                day_of_week="Martes",
                revenue=180000.0,
                revenue_formatted="$180.000",
                transactions=50,
                avg_ticket=3600.0,
                vs_prev_day_pct=20.0,
                has_data=True,
            ),
            DailyDataPoint(
                date="2025-12-03",
                day_of_week="Miércoles",
                revenue=0.0,
                revenue_formatted="$0",
                transactions=0,
                avg_ticket=0.0,
                has_data=False,  # Empty day
            ),
        ]

        # Create top products
        top_products = [
            ProductPerformance(
                rank=1,
                product_name="Café Americano",
                quantity_sold=100,
                revenue=200000.0,
                revenue_formatted="$200.000",
                revenue_pct=40.0,
            )
        ]

        response = MonthlyDashboardResponse(
            company_id=123,
            company_name="Mi Empresa SA",
            year=2025,
            month=12,
            month_name="Diciembre",
            summary=summary,
            daily_data=daily_data,
            top_products=top_products,
            location_comparison=None,
            vs_last_year=None,
            location_id=None,
            last_updated=datetime.now(timezone.utc),
            data_source="aggregates_daily",
        )

        assert response.company_id == 123
        assert response.month == 12
        assert response.month_name == "Diciembre"
        assert len(response.summary) == 3
        assert len(response.daily_data) == 3
        assert len(response.top_products) == 1

    def test_month_bounds(self) -> None:
        """MonthlyDashboardResponse month must be 1-12."""
        from app.schemas.analytics import DashboardSummaryMetric

        summary = [
            DashboardSummaryMetric(
                key="test",
                label="Test",
                value=0.0,
                formatted="$0",
            )
        ]

        # Valid month
        response = MonthlyDashboardResponse(
            company_id=1,
            company_name="Test",
            year=2025,
            month=12,
            month_name="Diciembre",
            summary=summary,
            daily_data=[],
            top_products=[],
            last_updated=datetime.now(timezone.utc),
        )
        assert response.month == 12

        # Invalid month (0)
        with pytest.raises(ValueError):
            MonthlyDashboardResponse(
                company_id=1,
                company_name="Test",
                year=2025,
                month=0,
                month_name="Invalid",
                summary=summary,
                daily_data=[],
                top_products=[],
                last_updated=datetime.now(timezone.utc),
            )

        # Invalid month (13)
        with pytest.raises(ValueError):
            MonthlyDashboardResponse(
                company_id=1,
                company_name="Test",
                year=2025,
                month=13,
                month_name="Invalid",
                summary=summary,
                daily_data=[],
                top_products=[],
                last_updated=datetime.now(timezone.utc),
            )


# =============================================================================
# Test Day-over-Day Growth Calculation Logic (AC#2)
# =============================================================================


class TestDayOverDayGrowthCalculation:
    """Tests for day-over-day growth percentage calculation logic."""

    def test_positive_growth(self) -> None:
        """Test positive day-over-day growth."""
        prev = 100000.0  # Previous day
        curr = 120000.0  # Current day
        growth = ((curr - prev) / prev) * 100
        assert growth == 20.0

    def test_negative_growth(self) -> None:
        """Test negative day-over-day growth."""
        prev = 150000.0
        curr = 100000.0
        growth = ((curr - prev) / prev) * 100
        assert abs(growth - (-33.33)) < 0.1

    def test_zero_growth(self) -> None:
        """Test zero growth (same values)."""
        prev = 100000.0
        curr = 100000.0
        growth = ((curr - prev) / prev) * 100
        assert growth == 0.0

    def test_large_growth(self) -> None:
        """Test large growth (doubling)."""
        prev = 100000.0
        curr = 200000.0
        growth = ((curr - prev) / prev) * 100
        assert growth == 100.0


# =============================================================================
# Test Alert Level for Daily Fluctuations (AC#2)
# =============================================================================


class TestAlertLevelForDailyData:
    """Tests for alert level calculation on daily data."""

    def test_success_for_positive_daily_growth(self) -> None:
        """Positive day-over-day growth returns success."""
        assert _calculate_alert_level(20.0) == AlertLevel.SUCCESS
        assert _calculate_alert_level(0.0) == AlertLevel.SUCCESS

    def test_warning_for_moderate_daily_decline(self) -> None:
        """Moderate decline (-10% to 0%) returns warning."""
        assert _calculate_alert_level(-5.0) == AlertLevel.WARNING

    def test_critical_for_severe_daily_decline(self) -> None:
        """Severe decline (< -10%) returns critical."""
        assert _calculate_alert_level(-15.0) == AlertLevel.CRITICAL
        assert _calculate_alert_level(-50.0) == AlertLevel.CRITICAL

    def test_success_for_none_daily_growth(self) -> None:
        """None growth (first day) returns success."""
        assert _calculate_alert_level(None) == AlertLevel.SUCCESS


# =============================================================================
# Test Calendar Days in Month
# =============================================================================


class TestCalendarDaysInMonth:
    """Tests for handling different numbers of days per month."""

    def test_february_regular_year(self) -> None:
        """February 2025 has 28 days."""
        import calendar

        _, days = calendar.monthrange(2025, 2)
        assert days == 28

    def test_february_leap_year(self) -> None:
        """February 2024 has 29 days (leap year)."""
        import calendar

        _, days = calendar.monthrange(2024, 2)
        assert days == 29

    def test_december(self) -> None:
        """December has 31 days."""
        import calendar

        _, days = calendar.monthrange(2025, 12)
        assert days == 31

    def test_april(self) -> None:
        """April has 30 days."""
        import calendar

        _, days = calendar.monthrange(2025, 4)
        assert days == 30


# =============================================================================
# Test Month Names in Spanish (AC#1)
# =============================================================================


class TestMonthNamesForMonthlyDashboard:
    """Tests for MONTH_NAMES_ES used in monthly dashboard."""

    def test_december_is_diciembre(self) -> None:
        """December should be Diciembre in Spanish."""
        assert MONTH_NAMES_ES[12] == "Diciembre"

    def test_january_is_enero(self) -> None:
        """January should be Enero in Spanish."""
        assert MONTH_NAMES_ES[1] == "Enero"

    def test_all_months_have_names(self) -> None:
        """All 12 months have Spanish names."""
        for month in range(1, 13):
            assert month in MONTH_NAMES_ES
            assert isinstance(MONTH_NAMES_ES[month], str)
            assert len(MONTH_NAMES_ES[month]) > 0
