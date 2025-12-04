"""
Location service for business logic.

Story 3.3: Multi-Location Management (Progressive Enhancement)
Handles location CRUD operations with tenant isolation and business rules.
"""

from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Company, Location
from app.schemas.location import LocationCreate, LocationUpdate


async def get_company_for_tenant(
    session: AsyncSession, company_id: int, tenant_id: int
) -> Company:
    """
    Get company by ID with tenant validation (RLS enforcement).

    Args:
        session: Database session with RLS context set
        company_id: ID of the company
        tenant_id: Tenant ID from current user

    Returns:
        Company if found and belongs to tenant

    Raises:
        HTTPException: 404 if company not found or doesn't belong to tenant
    """
    result = await session.execute(
        select(Company).where(
            Company.id == company_id,
            Company.tenant_id == tenant_id,
        )
    )
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empresa no encontrada",
        )

    return company


async def get_location_for_company(
    session: AsyncSession, location_id: int, tenant_id: int
) -> Location:
    """
    Get location by ID with tenant validation via company.

    Args:
        session: Database session with RLS context set
        location_id: ID of the location
        tenant_id: Tenant ID from current user

    Returns:
        Location if found and belongs to tenant's company

    Raises:
        HTTPException: 404 if location not found or doesn't belong to tenant
    """
    result = await session.execute(
        select(Location)
        .join(Company)
        .where(
            Location.id == location_id,
            Company.tenant_id == tenant_id,
            Location.deleted_at.is_(None),  # Exclude soft-deleted
        )
    )
    location = result.scalar_one_or_none()

    if not location:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ubicación no encontrada",
        )

    return location


async def list_locations(
    session: AsyncSession, company_id: int, tenant_id: int
) -> list[Location]:
    """
    List all locations for a company (AC#1).

    Ordered by is_primary DESC, created_at ASC.
    Only returns non-deleted locations.

    Args:
        session: Database session with RLS context set
        company_id: ID of the company
        tenant_id: Tenant ID from current user

    Returns:
        List of locations for the company
    """
    # Verify company belongs to tenant
    await get_company_for_tenant(session, company_id, tenant_id)

    result = await session.execute(
        select(Location)
        .where(
            Location.company_id == company_id,
            Location.deleted_at.is_(None),
        )
        .order_by(Location.is_primary.desc(), Location.created_at.asc())
    )

    return list(result.scalars().all())


async def create_location(
    session: AsyncSession,
    company_id: int,
    tenant_id: int,
    location_in: LocationCreate,
) -> Location:
    """
    Create a new location for a company (AC#2, AC#3).

    If this is the first location, auto-sets is_primary=True.
    Otherwise, is_primary=False.

    Args:
        session: Database session with RLS context set
        company_id: ID of the company
        tenant_id: Tenant ID from current user
        location_in: Location creation data

    Returns:
        Created location
    """
    # Verify company belongs to tenant
    await get_company_for_tenant(session, company_id, tenant_id)

    # Count existing locations to determine if this should be primary
    count_result = await session.execute(
        select(func.count())
        .select_from(Location)
        .where(
            Location.company_id == company_id,
            Location.deleted_at.is_(None),
        )
    )
    location_count = count_result.scalar() or 0

    # First location is automatically primary (AC#8 enforcement)
    is_primary = location_count == 0

    location = Location(
        company_id=company_id,
        name=location_in.name,
        address=location_in.address,
        website=location_in.website,
        is_primary=is_primary,
    )

    session.add(location)
    await session.commit()
    await session.refresh(location)

    return location


async def update_location(
    session: AsyncSession,
    location_id: int,
    tenant_id: int,
    location_in: LocationUpdate,
) -> Location:
    """
    Update a location (AC#4).

    Updates name, address, and website fields.
    Cannot change is_primary via this function (use set_primary_location instead).

    Args:
        session: Database session with RLS context set
        location_id: ID of the location to update
        tenant_id: Tenant ID from current user
        location_in: Location update data

    Returns:
        Updated location

    Raises:
        HTTPException: 400 if both address and website would be removed
    """
    location = await get_location_for_company(session, location_id, tenant_id)

    # Calculate what the new values would be
    new_name = location_in.name if location_in.name is not None else location.name
    new_address = (
        location_in.address if location_in.address is not None else location.address
    )
    new_website = (
        location_in.website if location_in.website is not None else location.website
    )

    # Allow explicitly setting to empty string (to remove)
    if "address" in location_in.model_fields_set and location_in.address == "":
        new_address = None
    if "website" in location_in.model_fields_set and location_in.website == "":
        new_website = None

    # Validate that at least one of address or website remains
    if not new_address and not new_website:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either address or website must be provided",
        )

    # Apply updates
    location.name = new_name
    location.address = new_address
    location.website = new_website
    location.updated_at = datetime.utcnow()

    session.add(location)
    await session.commit()
    await session.refresh(location)

    return location


async def delete_location(
    session: AsyncSession, location_id: int, tenant_id: int
) -> None:
    """
    Delete a location (AC#5, AC#6).

    Prevents deletion of the last location for a company.
    Uses hard delete (CASCADE handles transactions/aggregates).

    Operation is wrapped in an explicit nested transaction to ensure atomicity
    when reassigning primary location during deletion.

    Args:
        session: Database session with RLS context set
        location_id: ID of the location to delete
        tenant_id: Tenant ID from current user

    Raises:
        HTTPException: 400 if this is the last location
    """
    location = await get_location_for_company(session, location_id, tenant_id)

    # Count locations for this company
    count_result = await session.execute(
        select(func.count())
        .select_from(Location)
        .where(
            Location.company_id == location.company_id,
            Location.deleted_at.is_(None),
        )
    )
    location_count = count_result.scalar() or 0

    # AC#6: Prevent deletion of last location
    if location_count <= 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes eliminar la última ubicación. Una empresa debe tener al menos una ubicación.",
        )

    # Wrap deletion and primary reassignment in nested transaction for atomicity
    # This prevents race condition where deletion succeeds but primary reassignment fails
    async with session.begin_nested():
        # If deleting the primary location, need to assign a new primary
        if location.is_primary:
            # Find another location to make primary
            result = await session.execute(
                select(Location)
                .where(
                    Location.company_id == location.company_id,
                    Location.id != location_id,
                    Location.deleted_at.is_(None),
                )
                .limit(1)
            )
            new_primary = result.scalar_one_or_none()
            if new_primary:
                new_primary.is_primary = True
                session.add(new_primary)

        # Hard delete the location
        await session.delete(location)

    # Commit the outer transaction
    await session.commit()


async def set_primary_location(
    session: AsyncSession, location_id: int, tenant_id: int
) -> Location:
    """
    Set a location as the primary location (AC#7).

    Atomically:
    1. Unsets is_primary on current primary location
    2. Sets is_primary=TRUE on the selected location

    Args:
        session: Database session with RLS context set
        location_id: ID of the location to make primary
        tenant_id: Tenant ID from current user

    Returns:
        Updated location (now primary)
    """
    location = await get_location_for_company(session, location_id, tenant_id)

    # If already primary, just return
    if location.is_primary:
        return location

    # Unset current primary (if any)
    result = await session.execute(
        select(Location).where(
            Location.company_id == location.company_id,
            Location.is_primary.is_(True),
            Location.deleted_at.is_(None),
        )
    )
    current_primary = result.scalar_one_or_none()

    if current_primary:
        current_primary.is_primary = False
        current_primary.updated_at = datetime.utcnow()
        session.add(current_primary)
        # Flush to ensure constraint is satisfied before setting new primary
        await session.flush()

    # Set new primary
    location.is_primary = True
    location.updated_at = datetime.utcnow()
    session.add(location)

    await session.commit()
    await session.refresh(location)

    return location
