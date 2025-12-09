"""
Analytics schemas for dashboard data validation and API responses.

Story 3.6: Multi-Location Dashboard View Toggle
Handles dashboard metrics with location filtering support.

Story 5.1: Annual Dashboard Backend API
Adds MonthlyCardData, AnnualDashboardResponse, DashboardSummaryMetric schemas
for real analytics from aggregates_monthly table.
"""

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DashboardMetrics(BaseModel):
    """Schema for dashboard metrics data"""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "revenue": 5000000.0,
                "transaction_count": 1500,
                "avg_transaction": 3333.33,
                "growth_pct": 12.5,
            }
        }
    )

    revenue: float = Field(..., description="Total revenue")
    transaction_count: int = Field(..., description="Number of transactions")
    avg_transaction: float = Field(..., description="Average transaction value")
    growth_pct: float = Field(..., description="Growth percentage")


class LocationMetrics(BaseModel):
    """Schema for location-specific metrics in breakdown panel"""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": 1,
                "name": "Casa Matriz",
                "is_primary": True,
                "revenue": 2500000.0,
                "transaction_count": 750,
                "avg_transaction": 3333.33,
                "growth_pct": 15.0,
            }
        }
    )

    id: int = Field(..., description="Location ID")
    name: str = Field(..., description="Location name")
    is_primary: bool = Field(..., description="Whether this is the primary location")
    revenue: float = Field(..., description="Location revenue")
    transaction_count: int = Field(..., description="Number of transactions")
    avg_transaction: float = Field(..., description="Average transaction value")
    growth_pct: float | None = Field(
        None, description="Growth percentage vs previous year"
    )


class DashboardData(BaseModel):
    """Schema for dashboard response data (AC#1, AC#2, AC#3)"""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "company_id": 123,
                "location_id": None,
                "location_count": 3,
                "location_name": None,
                "metrics": {
                    "revenue": 5000000.0,
                    "transaction_count": 1500,
                    "avg_transaction": 3333.33,
                    "growth_pct": 12.5,
                },
                "location_breakdown": [
                    {
                        "id": 1,
                        "name": "Casa Matriz",
                        "is_primary": True,
                        "revenue": 2500000.0,
                        "transaction_count": 750,
                        "avg_transaction": 3333.33,
                        "growth_pct": 15.0,
                    }
                ],
            }
        }
    )

    company_id: int = Field(..., description="Company ID")
    location_id: int | None = Field(
        default=None, description="Location ID (null for company-level view)"
    )
    location_count: int = Field(..., description="Total number of locations")
    location_name: str | None = Field(
        default=None, description="Location name (for location-level view)"
    )
    metrics: DashboardMetrics = Field(..., description="Dashboard metrics")
    location_breakdown: list[LocationMetrics] | None = Field(
        default=None,
        description="Per-location metrics (only for company-level view)",
    )


class DashboardResponse(BaseModel):
    """Schema for wrapped dashboard response"""

    status: str = "success"
    data: DashboardData
    message: str | None = None


# =============================================================================
# Story 5.1: Annual Dashboard Backend API Schemas
# =============================================================================


class AlertLevel(str, Enum):
    """Alert level for growth metrics (AC#1)."""

    SUCCESS = "success"  # growth_pct >= 0 (✅)
    WARNING = "warning"  # -10 <= growth_pct < 0 (⚠️)
    CRITICAL = "critical"  # growth_pct < -10 (❌)


class DashboardView(str, Enum):
    """Dashboard view type for API parameter (AC#1)."""

    ANNUAL = "annual"
    MONTHLY = "monthly"
    DAILY = "daily"


class MonthlyCardData(BaseModel):
    """
    Schema for monthly card data in annual dashboard (AC#1, AC#4).

    Each card represents one month of the year with metrics and growth indicators.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "month": 1,
                "month_name": "Enero",
                "revenue": 2500000.0,
                "revenue_formatted": "$2.500.000",
                "transaction_count": 750,
                "avg_transaction": 3333.33,
                "growth_pct": 15.5,
                "growth_direction": "up",
                "alert_level": "success",
                "has_data": True,
            }
        }
    )

    month: int = Field(..., ge=1, le=12, description="Month number (1-12)")
    month_name: str = Field(..., description="Month name in Spanish")
    revenue: float = Field(..., description="Total revenue for the month")
    revenue_formatted: str = Field(
        ..., description="Revenue formatted as Chilean currency"
    )
    transaction_count: int = Field(..., description="Number of transactions")
    avg_transaction: float = Field(..., description="Average transaction value")
    growth_pct: float | None = Field(
        default=None,
        description="Growth percentage vs previous month (null if no previous data)",
    )
    growth_direction: Literal["up", "down", "flat"] | None = Field(
        default=None, description="Direction of growth (null if no growth data)"
    )
    alert_level: AlertLevel = Field(
        default=AlertLevel.SUCCESS, description="Alert level based on growth"
    )
    has_data: bool = Field(
        default=False, description="Whether this month has actual data"
    )


class DashboardSummaryMetric(BaseModel):
    """
    Schema for summary metric card in dashboard (AC#2).

    Represents one of the 3 key summary metrics:
    - Total annual revenue
    - Annual growth percentage
    - Average monthly revenue
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "key": "total_annual_revenue",
                "label": "Ingresos Anuales",
                "value": 30000000.0,
                "formatted": "$30.000.000",
                "change_pct": 12.5,
                "change_direction": "up",
                "alert_level": "success",
                "tooltip_key": "tooltip_annual_revenue",
            }
        }
    )

    key: str = Field(..., description="Unique identifier for the metric")
    label: str = Field(..., description="Display label in Spanish")
    value: float = Field(..., description="Raw numeric value")
    formatted: str = Field(..., description="Formatted value for display")
    change_pct: float | None = Field(
        default=None, description="Change percentage vs comparison period"
    )
    change_direction: Literal["up", "down", "flat"] | None = Field(
        default=None, description="Direction of change"
    )
    alert_level: AlertLevel = Field(
        default=AlertLevel.SUCCESS, description="Alert level based on change"
    )
    tooltip_key: str | None = Field(
        default=None, description="Key for tooltip translation"
    )


class LocationSummary(BaseModel):
    """Schema for location summary in annual dashboard."""

    id: int = Field(..., description="Location ID")
    name: str = Field(..., description="Location name")
    is_primary: bool = Field(..., description="Whether this is the primary location")
    revenue: float = Field(..., description="Annual revenue for this location")
    revenue_pct: float = Field(..., description="Percentage of total company revenue")


class AnnualDashboardResponse(BaseModel):
    """
    Schema for annual dashboard response (AC#1, AC#2, AC#3, AC#4).

    Contains 12 monthly cards, 3 summary metrics, and optional location breakdown.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "company_id": 123,
                "company_name": "Mi Empresa SA",
                "year": 2024,
                "summary": [
                    {
                        "key": "total_annual_revenue",
                        "label": "Ingresos Anuales",
                        "value": 30000000.0,
                        "formatted": "$30.000.000",
                        "change_pct": 12.5,
                        "change_direction": "up",
                        "alert_level": "success",
                        "tooltip_key": "tooltip_annual_revenue",
                    }
                ],
                "months": [
                    {
                        "month": 1,
                        "month_name": "Enero",
                        "revenue": 2500000.0,
                        "revenue_formatted": "$2.500.000",
                        "transaction_count": 750,
                        "avg_transaction": 3333.33,
                        "growth_pct": 15.5,
                        "growth_direction": "up",
                        "alert_level": "success",
                        "has_data": True,
                    }
                ],
                "locations": None,
                "location_id": None,
                "last_updated": "2024-01-15T12:00:00Z",
                "data_source": "aggregates_monthly",
            }
        }
    )

    company_id: int = Field(..., description="Company ID")
    company_name: str = Field(..., description="Company name")
    year: int = Field(..., description="Year for the dashboard data")
    summary: list[DashboardSummaryMetric] = Field(
        ..., description="3 key summary metrics"
    )
    months: list[MonthlyCardData] = Field(
        ..., min_length=12, max_length=12, description="12 monthly cards"
    )
    locations: list[LocationSummary] | None = Field(
        default=None,
        description="Location breakdown (null for single location or location-level view)",
    )
    location_id: int | None = Field(
        default=None,
        description="Location ID if filtered (null for company-level view)",
    )
    last_updated: datetime = Field(..., description="When data was last refreshed")
    data_source: str = Field(
        default="aggregates_monthly", description="Data source table"
    )


class AnnualDashboardApiResponse(BaseModel):
    """Wrapped API response for annual dashboard."""

    status: str = "success"
    data: AnnualDashboardResponse
    message: str | None = None


# =============================================================================
# Story 5.3: Monthly Dashboard Backend API Schemas
# =============================================================================


class DailyDataPoint(BaseModel):
    """
    Schema for daily data point in monthly dashboard (AC#2).

    Each data point represents one day of the month with metrics.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "date": "2025-12-01",
                "day_of_week": "Lunes",
                "revenue": 150000.0,
                "revenue_formatted": "$150.000",
                "transactions": 45,
                "avg_ticket": 3333.33,
                "vs_prev_day_pct": 12.5,
                "alert_level": "success",
                "has_data": True,
            }
        }
    )

    date: str = Field(..., description="Date in YYYY-MM-DD format")
    day_of_week: str = Field(
        ..., description="Day name in Spanish (Lunes, Martes, etc.)"
    )
    revenue: float = Field(..., description="Total revenue for the day")
    revenue_formatted: str = Field(
        ..., description="Revenue formatted as Chilean currency"
    )
    transactions: int = Field(..., description="Number of transactions")
    avg_ticket: float = Field(..., description="Average ticket value")
    vs_prev_day_pct: float | None = Field(
        default=None,
        description="Percentage change vs previous day (null if first day or no prev data)",
    )
    alert_level: AlertLevel = Field(
        default=AlertLevel.SUCCESS, description="Alert level based on growth"
    )
    has_data: bool = Field(
        default=False, description="Whether this day has actual data"
    )


class ProductPerformance(BaseModel):
    """
    Schema for product performance in monthly dashboard (AC#3).

    Each item represents a top product by revenue.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "rank": 1,
                "product_name": "Café Americano",
                "quantity_sold": 450,
                "revenue": 675000.0,
                "revenue_formatted": "$675.000",
                "revenue_pct": 15.5,
            }
        }
    )

    rank: int = Field(..., ge=1, le=10, description="Rank 1-10 by revenue")
    product_name: str = Field(..., description="Product name")
    quantity_sold: int = Field(..., description="Total quantity sold in the month")
    revenue: float = Field(..., description="Total revenue from this product")
    revenue_formatted: str = Field(
        ..., description="Revenue formatted as Chilean currency"
    )
    revenue_pct: float = Field(..., description="Percentage of total monthly revenue")


class LocationMonthlyData(BaseModel):
    """
    Schema for location comparison data in monthly dashboard (AC#4).

    Each item represents one location's performance for the month.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "location_id": 1,
                "name": "Casa Matriz",
                "revenue": 2500000.0,
                "revenue_formatted": "$2.500.000",
                "transactions": 750,
                "growth_pct": 15.5,
                "rank": 1,
            }
        }
    )

    location_id: int = Field(..., description="Location ID")
    name: str = Field(..., description="Location name")
    revenue: float = Field(..., description="Monthly revenue for this location")
    revenue_formatted: str = Field(
        ..., description="Revenue formatted as Chilean currency"
    )
    transactions: int = Field(..., description="Transaction count for the month")
    growth_pct: float | None = Field(
        default=None, description="Growth vs previous month (null if no prev data)"
    )
    rank: int = Field(..., ge=1, description="Rank by revenue among locations")


class MonthlyComparison(BaseModel):
    """
    Schema for year-over-year monthly comparison (AC#6).

    Compares current month to same month in previous year.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "previous_year_revenue": 2000000.0,
                "previous_year_formatted": "$2.000.000",
                "change_pct": 25.0,
                "change_direction": "up",
            }
        }
    )

    previous_year_revenue: float = Field(
        ..., description="Revenue from same month in previous year"
    )
    previous_year_formatted: str = Field(
        ..., description="Previous year revenue formatted"
    )
    change_pct: float = Field(..., description="Percentage change year-over-year")
    change_direction: Literal["up", "down", "flat"] = Field(
        ..., description="Direction of change"
    )


class MonthlyDashboardResponse(BaseModel):
    """
    Schema for monthly dashboard response (AC#1-6, AC#8).

    Contains daily data points, top products, and optional location breakdown.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "company_id": 123,
                "company_name": "Mi Empresa SA",
                "year": 2025,
                "month": 12,
                "month_name": "Diciembre",
                "summary": [
                    {
                        "key": "total_monthly_revenue",
                        "label": "Ingresos del Mes",
                        "value": 5000000.0,
                        "formatted": "$5.000.000",
                        "change_pct": 15.0,
                        "change_direction": "up",
                        "alert_level": "success",
                        "tooltip_key": "tooltip_monthly_revenue",
                    }
                ],
                "daily_data": [
                    {
                        "date": "2025-12-01",
                        "day_of_week": "Lunes",
                        "revenue": 150000.0,
                        "revenue_formatted": "$150.000",
                        "transactions": 45,
                        "avg_ticket": 3333.33,
                        "vs_prev_day_pct": None,
                        "alert_level": "success",
                        "has_data": True,
                    }
                ],
                "top_products": [
                    {
                        "rank": 1,
                        "product_name": "Café Americano",
                        "quantity_sold": 450,
                        "revenue": 675000.0,
                        "revenue_formatted": "$675.000",
                        "revenue_pct": 15.5,
                    }
                ],
                "location_comparison": None,
                "vs_last_year": None,
                "location_id": None,
                "last_updated": "2025-12-07T12:00:00Z",
                "data_source": "aggregates_daily",
            }
        }
    )

    company_id: int = Field(..., description="Company ID")
    company_name: str = Field(..., description="Company name")
    year: int = Field(..., description="Year for the dashboard data")
    month: int = Field(..., ge=1, le=12, description="Month number (1-12)")
    month_name: str = Field(..., description="Month name in Spanish")
    summary: list[DashboardSummaryMetric] = Field(
        ..., description="3 key summary metrics"
    )
    daily_data: list[DailyDataPoint] = Field(
        ..., description="Daily data points (28-31 days)"
    )
    top_products: list[ProductPerformance] = Field(
        ..., max_length=10, description="Top 10 products by revenue"
    )
    location_comparison: list[LocationMonthlyData] | None = Field(
        default=None,
        description="Location comparison (null for single location or location-level view)",
    )
    vs_last_year: MonthlyComparison | None = Field(
        default=None,
        description="Year-over-year comparison (null if no previous year data)",
    )
    location_id: int | None = Field(
        default=None,
        description="Location ID if filtered (null for company-level view)",
    )
    last_updated: datetime = Field(..., description="When data was last refreshed")
    data_source: str = Field(
        default="aggregates_daily", description="Data source table"
    )


class MonthlyDashboardApiResponse(BaseModel):
    """Wrapped API response for monthly dashboard."""

    status: str = "success"
    data: MonthlyDashboardResponse
    message: str | None = None
