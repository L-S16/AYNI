"""
Location schemas for validation and API responses.

Story 3.3: Multi-Location Management (Progressive Enhancement)
Handles location CRUD operations with address/website validation.
"""

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# URL regex pattern - allows http, https, or no scheme (assumes https)
# More lenient than HttpUrl but still validates basic URL structure
URL_PATTERN = re.compile(
    r"^(https?://)?"  # Optional scheme
    r"([a-zA-Z0-9]([a-zA-Z0-9-]*[a-zA-Z0-9])?\.)+"  # Domain
    r"[a-zA-Z]{2,}"  # TLD
    r"(:[0-9]+)?"  # Optional port
    r"(/.*)?$"  # Optional path
)


def validate_website_url(value: str | None) -> str | None:
    """Validate website URL format if provided."""
    if value is None or value == "":
        return value

    # Strip whitespace
    value = value.strip()

    if not URL_PATTERN.match(value):
        raise ValueError("Invalid website URL format. Example: https://example.com")

    return value


class LocationCreate(BaseModel):
    """Schema for creating a new location"""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Sucursal Las Condes",
                "address": "Av. Las Condes 456, Las Condes",
                "website": None,
            }
        }
    )

    name: str = Field(..., min_length=1, max_length=255, description="Location name")
    address: str | None = Field(
        default=None,
        description="Physical address (for stores)",
    )
    website: str | None = Field(
        default=None,
        max_length=255,
        description="Website URL (for online businesses)",
    )

    @field_validator("website")
    @classmethod
    def validate_website(cls, v: str | None) -> str | None:
        """Validate website URL format"""
        return validate_website_url(v)

    @model_validator(mode="after")
    def validate_address_or_website(self) -> "LocationCreate":
        """Validate that either address or website is provided (AC#2)"""
        if not self.address and not self.website:
            raise ValueError("Either address or website must be provided")
        return self


class LocationUpdate(BaseModel):
    """Schema for updating a location (AC#4)"""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "Sucursal Las Condes - Centro",
                "address": "Av. Las Condes 789, Las Condes",
            }
        }
    )

    name: str | None = Field(
        default=None, min_length=1, max_length=255, description="Location name"
    )
    address: str | None = Field(
        default=None,
        description="Physical address (for stores)",
    )
    website: str | None = Field(
        default=None,
        max_length=255,
        description="Website URL (for online businesses)",
    )

    @field_validator("website")
    @classmethod
    def validate_website(cls, v: str | None) -> str | None:
        """Validate website URL format"""
        return validate_website_url(v)


class LocationResponse(BaseModel):
    """Schema for location API response"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    name: str
    address: str | None
    website: str | None
    is_primary: bool
    created_at: datetime
    updated_at: datetime


class LocationListResponse(BaseModel):
    """Schema for list of locations response"""

    status: str = "success"
    data: list[LocationResponse]


class LocationSingleResponse(BaseModel):
    """Schema for single location wrapped response"""

    status: str = "success"
    data: LocationResponse
    message: str | None = None
