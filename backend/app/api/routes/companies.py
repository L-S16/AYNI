"""
Company management endpoints.

Handles company creation, updates, and querying with Chilean RUT validation
and multi-tenant isolation via RLS policies.
"""

from datetime import timedelta
from typing import Any

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlmodel import col

from app.api.deps import CurrentUser, SessionDep, set_tenant_context
from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token
from app.models import Company, Location, Tenant
from app.schemas.company import CompanyCreate, CompanyWithLocationsResponse

router = APIRouter(prefix="/companies", tags=["companies"])


@router.post(
    "",
    response_model=dict[str, Any],
    status_code=status.HTTP_201_CREATED,
)
async def create_company(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    company_in: CompanyCreate,
) -> dict[str, Any]:
    """
    Create a new company with automatic primary location.

    ## Business Logic:
    1. Validates user is verified (AC#3)
    2. For Chilean companies (CL), validates RUT format and check digit (AC#2)
    3. For non-Chilean companies, validates identifier uniqueness (AC#5)
    4. Creates company record
    5. Auto-creates primary location with "{Company Name} - Casa Matriz" (AC#3)
    6. Creates new tenant for the company
    7. Sets RLS context to new tenant (AC#4)

    ## Returns:
    - Wrapped API response with company data, primary location, and role
    - Success message in Spanish

    ## Errors:
    - 400: User not verified
    - 409: Duplicate identifier (RUT or other)
    - 422: Invalid RUT format or check digit
    """
    # AC#3: Verify user is verified before allowing company creation
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Usuario no verificado. Por favor verifica tu email antes de crear una empresa.",
        )

    # AC#2 & AC#5: Check for duplicate identifier (RUT validation happens in schema)
    existing_company_query = select(Company).where(
        col(Company.identifier) == company_in.identifier
    )
    result = await session.execute(existing_company_query)
    existing_company = result.scalar_one_or_none()

    if existing_company:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="RUT ya registrado"
            if company_in.country.upper() == "CL"
            else "Identificador ya registrado",
        )

    try:
        # Create tenant for this company (multi-tenant isolation)
        tenant = Tenant()
        session.add(tenant)
        await session.flush()  # Get tenant.id

        # AC#3: Create company record
        company = Company(
            tenant_id=tenant.id,
            name=company_in.name,
            country=company_in.country.upper(),
            identifier=company_in.identifier,
            industry=company_in.industry,
            timezone=company_in.timezone,
        )
        session.add(company)
        await session.flush()  # Get company.id

        # AC#3: Auto-create primary location "Casa Matriz"
        primary_location = Location(
            company_id=company.id,
            name=f"{company.name} - Casa Matriz",
            is_primary=True,
        )
        session.add(primary_location)

        # Update user's tenant_id to link them to the new company
        current_user.tenant_id = tenant.id
        session.add(current_user)

        # Commit transaction
        await session.commit()
        await session.refresh(company)
        await session.refresh(primary_location)

        # AC#4: Set RLS context for new tenant
        await set_tenant_context(session, tenant.id)

        # Generate new JWT tokens with tenant_id claim for authentication
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            subject=str(current_user.id),
            expires_delta=access_token_expires,
            tenant_id=tenant.id,
            role="owner",
            email=current_user.email,
        )

        refresh_token_expires = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        refresh_token = create_refresh_token(
            subject=str(current_user.id),
            expires_delta=refresh_token_expires,
        )

        # Return wrapped response format with Spanish success message
        return {
            "status": "success",
            "data": {
                "id": company.id,
                "name": company.name,
                "country": company.country,
                "identifier": company.identifier,
                "industry": company.industry,
                "timezone": company.timezone,
                "opt_in_benchmarking": company.opt_in_benchmarking,
                "is_demo": company.is_demo,
                "locations": [
                    {
                        "id": primary_location.id,
                        "name": primary_location.name,
                        "is_primary": primary_location.is_primary,
                    }
                ],
                "role": "owner",  # User who creates company is owner
                "created_at": company.created_at.isoformat(),
            },
            "message": "Empresa creada exitosamente",
            "access_token": access_token,
            "refresh_token": refresh_token,
        }

    except Exception as e:
        await session.rollback()
        # Log the error (in production, use proper logging)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al crear empresa: {str(e)}",
        )


@router.get("/me", response_model=CompanyWithLocationsResponse)
async def get_my_company(
    session: SessionDep,
    current_user: CurrentUser,
) -> Company:
    """
    Get current user's company with locations.

    ## Returns:
    - Company data with associated locations

    ## Errors:
    - 404: User has no associated company (tenant_id is None or invalid)
    """
    if not current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No tienes una empresa asociada",
        )

    # Query company for current tenant (RLS automatically filters)
    result = await session.execute(
        select(Company).where(Company.tenant_id == current_user.tenant_id)
    )
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empresa no encontrada",
        )

    # Load locations
    locations_result = await session.execute(
        select(Location).where(Location.company_id == company.id)
    )
    locations = locations_result.scalars().all()

    # Attach locations to company for response
    company.locations = list(locations)

    return company
