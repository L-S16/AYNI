"""
Location management endpoints.

Story 3.3: Multi-Location Management (Progressive Enhancement)
Handles location CRUD operations with RLS and RBAC enforcement.
"""

from fastapi import APIRouter, status

from app.api.deps import CurrentUser, SessionDep, check_company_role
from app.schemas.location import (
    LocationCreate,
    LocationListResponse,
    LocationResponse,
    LocationSingleResponse,
    LocationUpdate,
)
from app.services import location as location_service

router = APIRouter(tags=["locations"])


# ============================================================================
# Location CRUD Endpoints (AC#1-6)
# ============================================================================


@router.get(
    "/companies/{company_id}/locations",
    response_model=LocationListResponse,
)
async def list_locations(
    company_id: int,
    session: SessionDep,
    current_user: CurrentUser,
) -> LocationListResponse:
    """
    List all locations for a company (AC#1).

    ## Returns:
    - List of locations ordered by is_primary DESC, created_at ASC
    - Only shows current company's locations (RLS filtered)

    ## Authorization:
    - Any authenticated user with access to the company
    """
    locations = await location_service.list_locations(
        session, company_id, current_user.tenant_id
    )

    return LocationListResponse(
        status="success",
        data=[LocationResponse.model_validate(loc) for loc in locations],
    )


@router.post(
    "/companies/{company_id}/locations",
    response_model=LocationSingleResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_location(
    company_id: int,
    location_in: LocationCreate,
    session: SessionDep,
    current_user: CurrentUser,
) -> LocationSingleResponse:
    """
    Create a new location for a company (AC#2, AC#3).

    ## Request Body:
    - name: Location name (required)
    - address: Physical address (optional, for stores)
    - website: Website URL (optional, for online businesses)
    - At least one of address or website is required

    ## Business Logic:
    - First location is automatically set as primary
    - Subsequent locations default to is_primary=FALSE

    ## Authorization:
    - Only Owner or Manager roles can create locations (per-company RBAC)

    ## Returns:
    - Created location with success message
    """
    # Check if user has owner or manager role for THIS company
    await check_company_role(session, current_user.id, company_id, ["owner", "manager"])

    location = await location_service.create_location(
        session, company_id, current_user.tenant_id, location_in
    )

    return LocationSingleResponse(
        status="success",
        data=LocationResponse.model_validate(location),
        message="Ubicación creada exitosamente",
    )


@router.get(
    "/locations/{location_id}",
    response_model=LocationSingleResponse,
)
async def get_location(
    location_id: int,
    session: SessionDep,
    current_user: CurrentUser,
) -> LocationSingleResponse:
    """
    Get a single location by ID.

    ## Authorization:
    - Any authenticated user with access to the company

    ## Returns:
    - Location details
    """
    location = await location_service.get_location_for_company(
        session, location_id, current_user.tenant_id
    )

    return LocationSingleResponse(
        status="success",
        data=LocationResponse.model_validate(location),
    )


@router.put(
    "/locations/{location_id}",
    response_model=LocationSingleResponse,
)
async def update_location(
    location_id: int,
    location_in: LocationUpdate,
    session: SessionDep,
    current_user: CurrentUser,
) -> LocationSingleResponse:
    """
    Update a location (AC#4).

    ## Request Body:
    - name: Location name (optional)
    - address: Physical address (optional)
    - website: Website URL (optional)
    - At least one of address or website must remain after update

    ## Business Logic:
    - Cannot change is_primary via this endpoint (use set-primary instead)
    - Validation ensures address OR website remains after update

    ## Authorization:
    - Only Owner or Manager roles can update locations (per-company RBAC)

    ## Returns:
    - Updated location with success message
    """
    # First, get the location to check which company it belongs to
    location = await location_service.get_location_for_company(
        session, location_id, current_user.tenant_id
    )

    # Check if user has owner or manager role for this location's company
    await check_company_role(
        session, current_user.id, location.company_id, ["owner", "manager"]
    )

    # Now update the location
    location = await location_service.update_location(
        session, location_id, current_user.tenant_id, location_in
    )

    return LocationSingleResponse(
        status="success",
        data=LocationResponse.model_validate(location),
        message="Ubicación actualizada exitosamente",
    )


@router.delete(
    "/locations/{location_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_location(
    location_id: int,
    session: SessionDep,
    current_user: CurrentUser,
) -> None:
    """
    Delete a location (AC#5, AC#6).

    ## Business Logic:
    - Cannot delete the last location for a company
    - If deleting primary location, another location is promoted to primary
    - CASCADE deletes associated transactions and aggregates

    ## Authorization:
    - Only Owner or Manager roles can delete locations (per-company RBAC)

    ## Errors:
    - 400: Cannot delete last location
    - 404: Location not found

    ## Returns:
    - 204 No Content on success
    """
    # First, get the location to check which company it belongs to
    location = await location_service.get_location_for_company(
        session, location_id, current_user.tenant_id
    )

    # Check if user has owner or manager role for this location's company
    await check_company_role(
        session, current_user.id, location.company_id, ["owner", "manager"]
    )

    # Now delete the location
    await location_service.delete_location(session, location_id, current_user.tenant_id)


# ============================================================================
# Set Primary Endpoint (AC#7)
# ============================================================================


@router.post(
    "/locations/{location_id}/set-primary",
    response_model=LocationSingleResponse,
)
async def set_primary_location(
    location_id: int,
    session: SessionDep,
    current_user: CurrentUser,
) -> LocationSingleResponse:
    """
    Set a location as the primary location (AC#7).

    ## Business Logic:
    - Atomically unsets current primary and sets new primary
    - Only one location can be primary at any time (enforced by unique index)

    ## Authorization:
    - Only Owner or Manager roles can set primary location (per-company RBAC)

    ## Returns:
    - Updated location (now primary) with success message
    """
    # First, get the location to check which company it belongs to
    location = await location_service.get_location_for_company(
        session, location_id, current_user.tenant_id
    )

    # Check if user has owner or manager role for this location's company
    await check_company_role(
        session, current_user.id, location.company_id, ["owner", "manager"]
    )

    # Now set this location as primary
    location = await location_service.set_primary_location(
        session, location_id, current_user.tenant_id
    )

    return LocationSingleResponse(
        status="success",
        data=LocationResponse.model_validate(location),
        message="Ubicación principal actualizada",
    )
