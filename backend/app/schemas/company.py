"""
Company schemas for validation and API responses.

Handles Chilean RUT validation and company creation/update operations.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.utils.rut_validator import validate_and_format_rut


class CompanyCreate(BaseModel):
    """Schema for creating a new company"""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Mi Restaurante",
                "country": "CL",
                "identifier": "12.345.678-5",
                "industry": "Restaurant",
                "timezone": "America/Santiago",
            }
        }
    )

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


class CompanyUpdate(BaseModel):
    """Schema for updating company settings (Story 3.5)"""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Mi Restaurante Actualizado",
                "industry": "Distributor",
                "timezone": "America/Santiago",
                "currency": "USD",
                "fiscal_year_start": 4,
            }
        }
    )

    name: str | None = Field(default=None, min_length=1, max_length=255)
    industry: str | None = Field(default=None, max_length=100)
    timezone: str | None = Field(default=None, max_length=50)
    currency: str | None = Field(
        default=None,
        min_length=3,
        max_length=3,
        description="Currency code (CLP, USD, EUR)",
    )
    fiscal_year_start: int | None = Field(
        default=None, ge=1, le=12, description="Fiscal year start month (1-12)"
    )

    @field_validator("industry")
    @classmethod
    def validate_industry(cls, v: str | None) -> str | None:
        """Validate industry against allowed values (matches frontend dropdown)"""
        if v is None:
            return v

        allowed_industries = [
            "Restaurant",
            "Distributor",
            "Clothing",
            "Electronics",
            "Medical",
            "Other",
        ]
        if v not in allowed_industries:
            raise ValueError(
                f"Industry must be one of: {', '.join(allowed_industries)}"
            )
        return v

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, v: str | None) -> str | None:
        """Validate currency code is uppercase and in allowed list"""
        if v is None:
            return v

        v = v.upper()
        allowed_currencies = ["CLP", "USD", "EUR"]
        if v not in allowed_currencies:
            raise ValueError(
                f"Currency must be one of: {', '.join(allowed_currencies)}"
            )
        return v

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, v: str | None) -> str | None:
        """Validate timezone against pytz timezones"""
        if v is None:
            return v

        try:
            import pytz

            if v not in pytz.all_timezones:
                raise ValueError(f"Invalid timezone: {v}")
            return v
        except ImportError:
            # If pytz not available, skip validation
            return v


class LocationBase(BaseModel):
    """Base location information"""

    id: int
    name: str
    is_primary: bool


class CompanyResponse(BaseModel):
    """Schema for company API response"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    country: str
    identifier: str | None
    industry: str | None
    timezone: str
    currency: str  # Story 3.5
    fiscal_year_start: int  # Story 3.5
    opt_in_benchmarking: bool
    is_demo: bool
    created_at: datetime
    updated_at: datetime


class CompanyWithLocationsResponse(CompanyResponse):
    """Company response with associated locations"""

    model_config = ConfigDict(from_attributes=True)

    locations: list[LocationBase] = []
