"""
Location schemas for validation and API responses.

Story 3.3: Multi-Location Management (Progressive Enhancement)
Handles location CRUD operations with address/website validation.
"""

from datetime import datetime

from pydantic import BaseModel, Field, model_validator


class LocationCreate(BaseModel):
    """Schema for creating a new location"""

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

    @model_validator(mode="after")
    def validate_address_or_website(self) -> "LocationCreate":
        """Validate that either address or website is provided (AC#2)"""
        if not self.address and not self.website:
            raise ValueError("Either address or website must be provided")
        return self

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Sucursal Las Condes",
                "address": "Av. Las Condes 456, Las Condes",
                "website": None,
            }
        }


class LocationUpdate(BaseModel):
    """Schema for updating a location (AC#4)"""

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

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Sucursal Las Condes - Centro",
                "address": "Av. Las Condes 789, Las Condes",
            }
        }


class LocationResponse(BaseModel):
    """Schema for location API response"""

    id: int
    company_id: int
    name: str
    address: str | None
    website: str | None
    is_primary: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class LocationListResponse(BaseModel):
    """Schema for list of locations response"""

    status: str = "success"
    data: list[LocationResponse]


class LocationSingleResponse(BaseModel):
    """Schema for single location wrapped response"""

    status: str = "success"
    data: LocationResponse
    message: str | None = None
