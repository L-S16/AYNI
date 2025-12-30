"""
Pydantic schemas for API validation and serialization.
"""

from .benchmarking import (
    BenchmarkComparisonResponse,
    SectorAverageCreate,
    SectorAverageInDB,
    SectorAverageResponse,
    SectorListResponse,
)
from .company import (
    CompanyCreate,
    CompanyResponse,
    CompanyUpdate,
    CompanyWithLocationsResponse,
)

__all__ = [
    # Benchmarking schemas (Story 7-1)
    "BenchmarkComparisonResponse",
    "SectorAverageCreate",
    "SectorAverageInDB",
    "SectorAverageResponse",
    "SectorListResponse",
    # Company schemas
    "CompanyCreate",
    "CompanyResponse",
    "CompanyUpdate",
    "CompanyWithLocationsResponse",
]
