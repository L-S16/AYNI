"""
Benchmarking schemas for sector averages and cross-tenant comparison APIs.

Story 7-1: K-Anonymity Aggregation Engine
Defines schemas for sector averages with percentile data, ensuring
k-anonymity compliance (k=5 minimum companies per sector).

AC#4: Aggregate metrics include avg, median, p25, p50, p75, p90, company_count
AC#6: Redis caching schema compatibility
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SectorAverageBase(BaseModel):
    """Base schema for sector average data."""

    sector_id: int = Field(..., description="Sector ID")
    period_month: str = Field(
        ..., description="Period month in YYYY-MM-DD format (first of month)"
    )
    avg_revenue: float = Field(
        ..., ge=0, description="Average revenue across all opt-in companies"
    )
    median_revenue: float | None = Field(
        None, ge=0, description="50th percentile (median) revenue"
    )
    p25_revenue: float | None = Field(None, ge=0, description="25th percentile revenue")
    p75_revenue: float | None = Field(None, ge=0, description="75th percentile revenue")
    p90_revenue: float | None = Field(None, ge=0, description="90th percentile revenue")
    company_count: int = Field(
        ..., ge=5, description="Number of opt-in companies (k≥5 for privacy)"
    )


class SectorAverageCreate(SectorAverageBase):
    """Schema for creating a sector average record."""

    is_demo_data: bool = Field(
        default=False,
        description="True if demo/seed data (allows company_count < 5)",
    )


class SectorAverageResponse(SectorAverageBase):
    """Schema for sector average API response.

    Returned by benchmarking endpoints for displaying sector comparison data.
    All monetary values are in the company's currency (CLP for Chilean market).
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "sector_id": 1,
                "sector_code": "retail",
                "sector_name": "Retail / Comercio",
                "period_month": "2025-01-01",
                "avg_revenue": 15000000.0,
                "median_revenue": 12500000.0,
                "p25_revenue": 8000000.0,
                "p75_revenue": 20000000.0,
                "p90_revenue": 35000000.0,
                "company_count": 15,
                "cached_at": "2025-01-15T02:00:00Z",
            }
        }
    )

    sector_code: str | None = Field(
        None, description="Sector code (e.g., 'retail', 'food_service')"
    )
    sector_name: str | None = Field(None, description="Localized sector name (Spanish)")
    cached_at: datetime | None = Field(
        None, description="When this data was last cached"
    )


class SectorAverageInDB(SectorAverageBase):
    """Schema for sector average database record.

    Maps to the sector_averages table in the database.
    """

    id: int = Field(..., description="Primary key")
    total_revenue_sum: float = Field(
        ..., description="Sum of all company revenues (for incremental updates)"
    )
    is_demo_data: bool = Field(default=False, description="True if demo/seed data")
    calculated_at: datetime = Field(..., description="When averages were calculated")
    created_at: datetime = Field(..., description="Record creation timestamp")
    updated_at: datetime = Field(..., description="Record update timestamp")


class BenchmarkComparisonResponse(BaseModel):
    """Schema for company-to-sector benchmark comparison.

    Used by the benchmarking dashboard to show how a company compares
    to its sector peers.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "company_revenue": 18000000.0,
                "sector_avg_revenue": 15000000.0,
                "performance_score": 120.0,
                "percentile_rank": 75,
                "tier": "top_25",
                "sector_id": 1,
                "sector_code": "retail",
                "sector_name": "Retail / Comercio",
                "period_month": "2025-01-01",
                "company_count": 15,
            }
        }
    )

    company_revenue: float = Field(..., description="Company's revenue for the period")
    sector_avg_revenue: float = Field(..., description="Sector average revenue")
    performance_score: float = Field(
        ..., description="Performance index (company/sector * 100)"
    )
    percentile_rank: int = Field(
        ..., ge=0, le=100, description="Company's percentile rank in sector"
    )
    tier: str = Field(..., description="Performance tier: top_10, top_25, top_50, rest")
    sector_id: int = Field(..., description="Sector ID")
    sector_code: str = Field(..., description="Sector code")
    sector_name: str = Field(..., description="Localized sector name")
    period_month: str = Field(..., description="Period month (YYYY-MM-DD)")
    company_count: int = Field(
        ..., description="Number of companies in sector comparison"
    )


class SectorListResponse(BaseModel):
    """Schema for listing available sectors."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": 1,
                "code": "retail",
                "name_es": "Retail / Comercio",
                "name_en": "Retail",
            }
        }
    )

    id: int = Field(..., description="Sector ID")
    code: str = Field(..., description="Sector code")
    name_es: str = Field(..., description="Spanish name")
    name_en: str = Field(..., description="English name")
