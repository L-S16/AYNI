"""
Company schemas for validation and API responses.

Handles Chilean RUT validation and company creation/update operations.
"""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.utils.rut_validator import validate_and_format_rut


class CompanyCreate(BaseModel):
    """Schema for creating a new company"""

    name: str = Field(..., min_length=1, max_length=255, description="Company name")
    country: str = Field(
        ...,
        min_length=2,
        max_length=2,
        description="Country code (ISO 3166-1 alpha-2, e.g., CL, US)",
    )
    identifier: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Company identifier (RUT for Chile, Tax ID for others)",
    )
    industry: str | None = Field(
        default=None,
        max_length=100,
        description="Industry type (Restaurant, Distributor, Clothing, etc.)",
    )
    timezone: str = Field(
        default="America/Santiago",
        max_length=50,
        description="Timezone for the company",
    )

    @field_validator("country")
    @classmethod
    def validate_country(cls, v: str) -> str:
        """Validate country code is uppercase"""
        return v.upper()

    @field_validator("identifier")
    @classmethod
    def validate_identifier(cls, v: str, info) -> str:
        """
        Validate and format identifier.
        For Chile (CL), validates RUT format and check digit.
        For other countries, just strips whitespace.
        """
        # Access country from the values dict
        country = info.data.get("country", "").upper()

        if country == "CL":
            # Chilean RUT validation with check digit
            try:
                return validate_and_format_rut(v)
            except ValueError as e:
                # Re-raise with Pydantic-friendly error
                raise ValueError(str(e))
        else:
            # For non-Chilean companies, just clean up whitespace
            return v.strip()

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Mi Restaurante",
                "country": "CL",
                "identifier": "12.345.678-5",
                "industry": "Restaurant",
                "timezone": "America/Santiago",
            }
        }


class CompanyUpdate(BaseModel):
    """Schema for updating company settings"""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    industry: str | None = Field(default=None, max_length=100)
    timezone: str | None = Field(default=None, max_length=50)


class LocationBase(BaseModel):
    """Base location information"""

    id: int
    name: str
    is_primary: bool


class CompanyResponse(BaseModel):
    """Schema for company API response"""

    id: int
    name: str
    country: str
    identifier: str | None
    industry: str | None
    timezone: str
    opt_in_benchmarking: bool
    is_demo: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CompanyWithLocationsResponse(CompanyResponse):
    """Company response with associated locations"""

    locations: list[LocationBase] = []

    class Config:
        from_attributes = True
