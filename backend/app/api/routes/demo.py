"""
Demo company creation endpoints for Story 3.2
"""
from fastapi import APIRouter, HTTPException, status
from sqlmodel import select

from app.api.deps import CurrentUser, SessionDep, set_tenant_context
from app.models import Company
from app.services import demo_company as demo_service

router = APIRouter()


@router.get("/demo-status")
async def get_demo_status(
    current_user: CurrentUser,
    session: SessionDep,
) -> dict:
    """
    Check if user has created a demo company.

    Returns:
        dict: {demo_created: bool, has_companies: bool}

    AC#1: Used by frontend to determine if industry modal should be shown on first login.
    """
    # Check if user has any companies (query by tenant_id, not owner_id)
    statement = select(Company).where(Company.tenant_id == current_user.tenant_id)
    result = await session.execute(statement)
    companies = result.scalars().all()

    return {
        "status": "success",
        "data": {
            "demo_created": current_user.demo_created,
            "has_companies": len(companies) > 0,
        },
    }


@router.post("/create")
async def create_demo_company(
    industry: str,
    current_user: CurrentUser,
    session: SessionDep,
) -> dict:
    """
    Create demo company with synthetic data.

    Args:
        industry: One of Restaurant, Distributor, Clothing, Electronics, Medical

    Returns:
        dict: Company data with task_id for background data generation

    AC#2: Creates demo company with is_demo=TRUE, triggers synthetic data generation
    """
    # Validate industry
    VALID_INDUSTRIES = [
        "Restaurant",
        "Distributor",
        "Clothing",
        "Electronics",
        "Medical",
    ]
    if industry not in VALID_INDUSTRIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid industry. Must be one of: {', '.join(VALID_INDUSTRIES)}",
        )

    # Check if user already created demo
    if current_user.demo_created:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Demo company already created for this user",
        )

    try:
        # Call demo company creation service
        result = await demo_service.create_demo_company(
            session=session,
            user=current_user,
            industry=industry,
        )

        # CRITICAL: Use returned tenant_id directly to prevent race conditions
        # This avoids querying for "most recent demo" which could return wrong tenant in concurrent scenarios
        tenant_id = result["data"]["tenant_id"]
        await set_tenant_context(session, tenant_id)

        return result

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al crear empresa demo: {str(e)}",
        )
