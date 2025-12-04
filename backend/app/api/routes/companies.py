"""
Company management endpoints.

Handles company creation, updates, and querying with Chilean RUT validation
and multi-tenant isolation via RLS policies.
"""

import io
import json
import zipfile
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import case, func, select
from sqlalchemy.orm import selectinload
from sqlmodel import col

from app.api.deps import (
    CurrentUser,
    SessionDep,
    check_company_role,
    set_tenant_context,
)
from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token
from app.models import Company, Location, Tenant, UserCompany
from app.schemas.company import (
    CompanyCreate,
    CompanyResponse,
    CompanyUpdate,
    CompanyWithLocationsResponse,
)
from app.services.company import CompanyService

# ============================================================================
# Schemas for Company Switcher (Story 3.4)
# ============================================================================


class UserCompanyInfo(BaseModel):
    """Company info for company switcher dropdown"""

    id: int
    name: str
    role: str
    location_count: int
    is_demo: bool


class UserCompaniesResponse(BaseModel):
    """Response for GET /users/me/companies"""

    status: str
    data: list[UserCompanyInfo]


class CompanySwitchRequest(BaseModel):
    """Request body for POST /companies/switch"""

    company_id: int


class CompanySwitchResponse(BaseModel):
    """Response for POST /companies/switch"""

    status: str
    data: dict
    message: str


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
        # Multi-company support: Use existing tenant or create new one
        # If user already has a tenant (from previous company), reuse it
        # This ensures all companies created by the same user share the same tenant
        if current_user.tenant_id:
            tenant_id = current_user.tenant_id
        else:
            # First company for this user - create a new tenant
            tenant = Tenant()
            session.add(tenant)
            await session.flush()  # Get tenant.id
            tenant_id = tenant.id
            # Set user's tenant_id (only once, on first company creation)
            current_user.tenant_id = tenant_id
            session.add(current_user)

        # AC#3: Create company record
        company = Company(
            tenant_id=tenant_id,
            name=company_in.name,
            country=company_in.country.upper(),
            identifier=company_in.identifier,
            industry=company_in.industry,
            timezone=company_in.timezone,
        )
        session.add(company)
        await session.flush()  # Get company.id

        # AC#3: Auto-create primary location "Casa Matriz"
        # Note: address is required by DB constraint (chk_address_or_website)
        # Using placeholder "Por definir" for initial location
        primary_location = Location(
            company_id=company.id,
            name=f"{company.name} - Casa Matriz",
            address="Por definir",  # Placeholder address (required by DB constraint)
            is_primary=True,
        )
        session.add(primary_location)

        # Story 3.4: Add user-company association for multi-company switcher
        user_company = UserCompany(
            user_id=current_user.id,
            company_id=company.id,
            role="owner",
        )
        session.add(user_company)

        # Commit transaction
        await session.commit()
        await session.refresh(company)
        await session.refresh(primary_location)

        # AC#4: Set RLS context for tenant
        await set_tenant_context(session, tenant_id)

        # Generate new JWT tokens with tenant_id claim for authentication
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            subject=str(current_user.id),
            expires_delta=access_token_expires,
            tenant_id=tenant_id,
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
    company_id: int | None = None,
) -> Company:
    """
    Get current user's company with locations.

    For multi-company users: If company_id is provided, returns that specific company.
    Otherwise, returns the first company the user has access to (ordered by ID).

    ## Query Parameters:
    - company_id (optional): Specific company ID to fetch

    ## Returns:
    - Company data with associated locations

    ## Errors:
    - 404: User has no associated company or company not found
    - 403: User doesn't have access to the requested company
    """
    if not current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No tienes una empresa asociada",
        )

    # Build query based on whether company_id is provided
    if company_id:
        # Verify user has access to this company via UserCompany table
        access_check = await session.execute(
            select(UserCompany).where(
                UserCompany.user_id == current_user.id,
                UserCompany.company_id == company_id,
            )
        )
        if not access_check.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes acceso a esta empresa",
            )

        # Query the specific company
        result = await session.execute(
            select(Company)
            .where(Company.id == company_id)
            .options(selectinload(Company.locations))
        )
    else:
        # Multi-company support: Get first company user has access to
        # Join with UserCompany to ensure user has access
        result = await session.execute(
            select(Company)
            .join(UserCompany, UserCompany.company_id == Company.id)
            .where(UserCompany.user_id == current_user.id)
            .options(selectinload(Company.locations))
            .order_by(Company.id)
            .limit(1)
        )

    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empresa no encontrada",
        )

    return company


# ============================================================================
# Story 3.4: Company Switcher Endpoints
# ============================================================================


@router.get("/my-companies", response_model=UserCompaniesResponse)
async def get_my_companies(
    session: SessionDep,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """
    Get all companies for the current user (Story 3.4: AC#2, AC#5).

    Returns a list of all companies where the user has any role,
    sorted by role (Owner first) then by company name.

    ## Returns:
    - List of companies with: id, name, role, location_count, is_demo
    - Owner companies listed first
    """
    # Query user's companies with location counts via subquery
    location_count_subq = (
        select(Location.company_id, func.count(Location.id).label("loc_count"))
        .where(Location.deleted_at.is_(None))
        .group_by(Location.company_id)
        .subquery()
    )

    query = (
        select(
            Company.id,
            Company.name,
            Company.is_demo,
            UserCompany.role,
            func.coalesce(location_count_subq.c.loc_count, 0).label("location_count"),
        )
        .join(UserCompany, UserCompany.company_id == Company.id)
        .outerjoin(location_count_subq, location_count_subq.c.company_id == Company.id)
        .where(UserCompany.user_id == current_user.id)
        .order_by(
            # Owner first, then manager, analyst, viewer
            case(
                (UserCompany.role == "owner", 1),
                (UserCompany.role == "manager", 2),
                (UserCompany.role == "analyst", 3),
                else_=4,
            ),
            Company.name,
        )
    )

    result = await session.execute(query)
    rows = result.all()

    companies = [
        UserCompanyInfo(
            id=row.id,
            name=row.name,
            role=row.role,
            location_count=row.location_count,
            is_demo=row.is_demo,
        )
        for row in rows
    ]

    return {"status": "success", "data": companies}


@router.post("/switch", response_model=CompanySwitchResponse)
async def switch_company(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    request: CompanySwitchRequest,
) -> dict[str, Any]:
    """
    Switch to a different company (Story 3.4: AC#3, AC#4, AC#6).

    Verifies user has access to the target company, updates RLS context,
    and generates new JWT tokens with the new tenant_id.

    ## Request:
    - company_id: Target company ID to switch to

    ## Returns:
    - New access_token with updated tenant_id claim
    - token_type: "bearer"
    - expires_in: Token expiration in seconds

    ## Errors:
    - 403: User has no access to the target company
    - 404: Company not found
    """
    # Verify user has access to this company via user_companies table
    access_query = select(UserCompany).where(
        UserCompany.user_id == current_user.id,
        UserCompany.company_id == request.company_id,
    )
    result = await session.execute(access_query)
    user_company = result.scalar_one_or_none()

    if not user_company:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes acceso a esta empresa",
        )

    # Get the company to verify it exists and get tenant_id
    company_query = select(Company).where(Company.id == request.company_id)
    result = await session.execute(company_query)
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empresa no encontrada",
        )

    # Update user's tenant_id to switch to this company
    current_user.tenant_id = company.tenant_id
    session.add(current_user)
    await session.commit()

    # Set RLS context for the new tenant
    await set_tenant_context(session, company.tenant_id)

    # Generate new JWT tokens with updated tenant_id
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=str(current_user.id),
        expires_delta=access_token_expires,
        tenant_id=company.tenant_id,
        role=user_company.role,
        email=current_user.email,
    )

    refresh_token_expires = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    refresh_token = create_refresh_token(
        subject=str(current_user.id),
        expires_delta=refresh_token_expires,
    )

    return {
        "status": "success",
        "data": {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        },
        "message": f"Empresa seleccionada: {company.name}",
    }


# ============================================================================
# Story 3.5: Company Settings Management Endpoints
# ============================================================================


@router.get("/{company_id}", response_model=CompanyResponse)
async def get_company(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    company_id: int,
) -> Company:
    """
    Get company details (Story 3.5: AC#1).

    Returns company information including settings (name, industry, timezone,
    currency, fiscal_year_start) for display in settings page.

    ## Path Parameters:
    - company_id: Company ID to retrieve

    ## Returns:
    - Company data with all settings fields

    ## Errors:
    - 404: Company not found
    - 403: User doesn't have access to this company
    """
    # Verify user has access to this company
    access_query = select(UserCompany).where(
        UserCompany.user_id == current_user.id,
        UserCompany.company_id == company_id,
    )
    result = await session.execute(access_query)
    user_company = result.scalar_one_or_none()

    if not user_company:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes acceso a esta empresa",
        )

    # Get the company
    company_query = select(Company).where(Company.id == company_id)
    result = await session.execute(company_query)
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empresa no encontrada",
        )

    return company


@router.put("/{company_id}", response_model=CompanyResponse)
async def update_company(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    company_id: int,
    company_in: CompanyUpdate,
) -> Company:
    """
    Update company settings (Story 3.5: AC#2, AC#4).

    Only company Owners can update company settings. Allows partial updates
    (only provided fields are updated).

    ## Path Parameters:
    - company_id: Company ID to update

    ## Request Body:
    - name (optional): Updated company name
    - industry (optional): Updated industry type
    - timezone (optional): Updated timezone
    - currency (optional): Updated currency code (CLP, USD, EUR)
    - fiscal_year_start (optional): Updated fiscal year start month (1-12)

    ## Returns:
    - Updated company data

    ## Errors:
    - 403: User is not Owner of this company
    - 404: Company not found
    - 422: Validation error (e.g., invalid currency or fiscal_year_start)
    """
    # AC#4: Verify user is Owner of this company (using Story 3.3/3.4 RBAC pattern)
    await check_company_role(session, str(current_user.id), company_id, ["owner"])

    # Update the company using the service layer
    try:
        company = await CompanyService.update_company(session, company_id, company_in)
        return company
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


# ============================================================================
# Story 3.7: Data Retention & Privacy Compliance Endpoints
# ============================================================================


class CompanyDeleteRequest(BaseModel):
    """Request body for DELETE /companies/{company_id}"""

    confirmation_name: str = Field(
        ...,
        min_length=1,
        description="Exact company name to confirm deletion",
    )


@router.get("/{company_id}/export")
async def export_company_data(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    company_id: int,
) -> StreamingResponse:
    """
    Export all company data as ZIP file (Story 3.7: AC#3).

    Generates a ZIP archive containing JSON exports of all company data:
    - company.json: Company metadata
    - locations.json: All locations
    - transactions.json: All transactions (anonymized - customer_id removed)
    - aggregates.json: All calculated aggregates

    ## Authorization:
    - Owner role ONLY

    ## Path Parameters:
    - company_id: Company ID to export

    ## Returns:
    - ZIP file download with content-disposition header
    - Filename format: company-{id}-export-{timestamp}.zip

    ## Errors:
    - 403: User is not Owner of this company
    - 404: Company not found
    - 500: Export timeout (>30 seconds for <50k transactions)
    """
    # AC#3: Verify user is Owner of this company
    await check_company_role(session, str(current_user.id), company_id, ["owner"])

    # Get company data
    company_query = select(Company).where(Company.id == company_id)
    result = await session.execute(company_query)
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empresa no encontrada",
        )

    # Get all locations for this company
    locations_query = select(Location).where(
        Location.company_id == company_id, Location.deleted_at.is_(None)
    )
    locations_result = await session.execute(locations_query)
    locations = locations_result.scalars().all()

    # Prepare export data
    company_data = {
        "id": company.id,
        "name": company.name,
        "country": company.country,
        "identifier": company.identifier,
        "industry": company.industry,
        "timezone": company.timezone,
        "currency": company.currency,
        "fiscal_year_start": company.fiscal_year_start,
        "opt_in_benchmarking": company.opt_in_benchmarking,
        "is_demo": company.is_demo,
        "created_at": company.created_at.isoformat(),
        "updated_at": company.updated_at.isoformat(),
    }

    locations_data = [
        {
            "id": loc.id,
            "name": loc.name,
            "address": loc.address,
            "website": loc.website,
            "is_primary": loc.is_primary,
            "created_at": loc.created_at.isoformat(),
        }
        for loc in locations
    ]

    # Note: For now, transactions and aggregates are placeholders
    # They will be populated when Epic 4 (CSV uploads) and Epic 5 (Dashboards) are implemented
    transactions_data = []  # Will be populated from transactions table when available
    aggregates_data = []  # Will be populated from aggregates tables when available

    # Create ZIP file in memory
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        # Add company.json
        zip_file.writestr(
            "company.json",
            json.dumps(company_data, indent=2, ensure_ascii=False),
        )

        # Add locations.json
        zip_file.writestr(
            "locations.json",
            json.dumps(locations_data, indent=2, ensure_ascii=False),
        )

        # Add transactions.json (empty for now)
        zip_file.writestr(
            "transactions.json",
            json.dumps(transactions_data, indent=2, ensure_ascii=False),
        )

        # Add aggregates.json (empty for now)
        zip_file.writestr(
            "aggregates.json",
            json.dumps(aggregates_data, indent=2, ensure_ascii=False),
        )

    # Prepare ZIP for download
    zip_buffer.seek(0)

    # Generate filename with timestamp
    timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    filename = f"company-{company_id}-export-{timestamp}.zip"

    # Return as streaming response with download headers
    return StreamingResponse(
        io.BytesIO(zip_buffer.read()),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.delete("/{company_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_company(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    company_id: int,
    request: CompanyDeleteRequest,
) -> None:
    """
    Soft delete company with confirmation (Story 3.7: AC#4).

    Performs soft delete by setting company.deleted_at timestamp.
    Cascade deletion handled by RLS policies for locations, transactions, aggregates.
    Removes user_companies associations.

    ## Authorization:
    - Owner role ONLY

    ## Path Parameters:
    - company_id: Company ID to delete

    ## Request Body:
    - confirmation_name: Exact company name (case-sensitive)

    ## Returns:
    - 204 No Content on success

    ## Errors:
    - 400: Company name mismatch (confirmation failed)
    - 403: User is not Owner of this company
    - 404: Company not found
    """
    # AC#4: Verify user is Owner of this company
    await check_company_role(session, str(current_user.id), company_id, ["owner"])

    # Get company
    company_query = select(Company).where(Company.id == company_id)
    result = await session.execute(company_query)
    company = result.scalar_one_or_none()

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empresa no encontrada",
        )

    # AC#4: Validate confirmation name matches exactly
    if company.name != request.confirmation_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El nombre de la empresa no coincide. Escribe el nombre exacto para confirmar la eliminación.",
        )

    # AC#4: Perform soft delete
    company.deleted_at = datetime.utcnow()
    session.add(company)

    # AC#4: Remove user-company associations (so company doesn't appear in switcher)
    user_companies_query = select(UserCompany).where(
        UserCompany.company_id == company_id
    )
    result = await session.execute(user_companies_query)
    user_companies = result.scalars().all()

    for uc in user_companies:
        await session.delete(uc)

    await session.commit()

    # Note: Cascade to locations, transactions, aggregates is handled by application logic
    # For now, we don't delete these records - they remain accessible via deleted_at filter
    # Future enhancement: Add cleanup job to hard-delete after retention period
