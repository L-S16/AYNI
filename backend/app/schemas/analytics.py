"""
Analytics schemas for dashboard data validation and API responses.

Story 3.6: Multi-Location Dashboard View Toggle
Handles dashboard metrics with location filtering support.
"""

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
    growth_pct: float = Field(..., description="Growth percentage")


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
