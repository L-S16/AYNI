"""
Demo company creation service for Story 3.2

This service orchestrates demo company creation with:
- Company record with is_demo=TRUE
- 3 demo locations (Casa Matriz, Sucursal 1, Sucursal 2)
- User.demo_created flag update
"""

from datetime import timedelta
from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import set_tenant_context
from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token
from app.models import Company, Location, Tenant, User, UserCompany
from app.services.synthetic_data import generate_synthetic_transactions


async def create_demo_company(
    session: AsyncSession,
    user: User,
    industry: str,
) -> dict[str, Any]:
    """
    Create demo company with 3 locations and set user.demo_created flag.

    Args:
        session: AsyncSession - Database session
        user: User - Current authenticated user
        industry: str - Selected industry (Restaurant, Distributor, etc.)

    Returns:
        dict: Company data with locations and JWT tokens

    Raises:
        Exception: If any step fails (transaction will be rolled back)

    AC#2: Creates demo company with is_demo=TRUE
    AC#3: Creates 3 demo locations
    """
    try:
        # Create tenant for multi-tenant isolation
        tenant = Tenant()
        session.add(tenant)
        await session.flush()  # Get tenant.id

        # CRITICAL: Set RLS context immediately after tenant creation
        # This ensures all subsequent DB operations respect tenant isolation
        await set_tenant_context(session, tenant.id)

        # AC#2: Create demo company
        demo_rut = f"DEMO-{uuid4()}"  # Unique demo identifier
        company = Company(
            tenant_id=tenant.id,
            name=f"Demo - {industry}",
            country="CL",
            identifier=demo_rut,
            industry=industry,
            timezone="America/Santiago",
            is_demo=True,  # CRITICAL: Mark as demo company
        )
        session.add(company)
        await session.flush()  # Get company.id

        # AC#3: Create 3 demo locations
        location_1 = Location(
            company_id=company.id,
            name=f"{company.name} - Casa Matriz",
            address="Av. Providencia 123, Santiago",
            is_primary=True,
        )
        location_2 = Location(
            company_id=company.id,
            name=f"{company.name} - Sucursal 1",
            address="Av. Las Condes 456, Las Condes",
            is_primary=False,
        )
        location_3 = Location(
            company_id=company.id,
            name=f"{company.name} - Sucursal 2",
            address="Av. Apoquindo 789, Las Condes",
            is_primary=False,
        )
        session.add_all([location_1, location_2, location_3])
        await session.flush()

        # Update user's tenant_id to link them to the demo company
        user.tenant_id = tenant.id
        # Set demo_created flag to TRUE
        user.demo_created = True
        session.add(user)
        await session.flush()  # Write user changes but don't commit yet

        # Create UserCompany record for multi-company support (Story 3.4)
        # This allows the /api/v1/companies/me endpoint to find the company
        user_company = UserCompany(
            user_id=user.id,
            company_id=company.id,
            role="owner",  # Demo creator is the owner
        )
        session.add(user_company)
        await session.flush()

        # AC#4: Generate synthetic transactions (10,000 transactions, 12 months)
        # NOTE: synthetic_data service uses flush() only, no commit
        transaction_count = await generate_synthetic_transactions(
            session=session,
            company_id=company.id,
            location_ids=[location_1.id, location_2.id, location_3.id],
            industry=industry,
            months=12,
            target_count=10000,
        )

        # CRITICAL: Single commit point for entire transaction
        # This ensures atomicity: if anything fails, everything rolls back
        await session.commit()

        # Refresh to get all database-generated values
        await session.refresh(company)
        await session.refresh(location_1)
        await session.refresh(location_2)
        await session.refresh(location_3)

        # Generate JWT tokens with tenant_id claim
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            subject=str(user.id),
            expires_delta=access_token_expires,
            tenant_id=tenant.id,
            role="owner",
            email=user.email,
        )

        refresh_token_expires = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        refresh_token = create_refresh_token(
            subject=str(user.id),
            expires_delta=refresh_token_expires,
        )

        # Return wrapped response with company and locations
        return {
            "status": "success",
            "data": {
                "company": {
                    "id": company.id,
                    "name": company.name,
                    "country": company.country,
                    "identifier": company.identifier,
                    "industry": company.industry,
                    "timezone": company.timezone,
                    "is_demo": company.is_demo,
                    "created_at": company.created_at.isoformat(),
                },
                "locations": [
                    {
                        "id": location_1.id,
                        "name": location_1.name,
                        "address": location_1.address,
                        "is_primary": location_1.is_primary,
                    },
                    {
                        "id": location_2.id,
                        "name": location_2.name,
                        "address": location_2.address,
                        "is_primary": location_2.is_primary,
                    },
                    {
                        "id": location_3.id,
                        "name": location_3.name,
                        "address": location_3.address,
                        "is_primary": location_3.is_primary,
                    },
                ],
                "transaction_count": transaction_count,
                "data_generation_status": "completed",
                "tenant_id": tenant.id,  # CRITICAL: Return tenant_id to prevent race conditions
            },
            "message": f"Empresa demo creada exitosamente con {transaction_count:,} transacciones de prueba.",
            "access_token": access_token,
            "refresh_token": refresh_token,
        }

    except Exception as e:
        await session.rollback()
        raise e  # Re-raise to be handled by endpoint
