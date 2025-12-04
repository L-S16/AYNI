"""
Demo company restrictions utilities for Story 3.2

These utilities enforce restrictions on demo companies per AC#7.
"""

from fastapi import HTTPException, status
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models import Company


async def check_not_demo_company(
    session: AsyncSession,
    company_id: int,
) -> None:
    """
    Check if company is a demo company and raise error if so.

    This function should be called at the start of any endpoint that
    demo companies should not be able to access (e.g., CSV upload, billing).

    Args:
        session: AsyncSession - Database session
        company_id: int - Company ID to check

    Raises:
        HTTPException: 400 if company is a demo company

    AC#7: Demo companies blocked from CSV uploads

    Usage:
        ```python
        @router.post("/data/upload")
        async def upload_csv(
            session: SessionDep,
            current_user: CurrentUser,
        ):
            # Block demo companies from uploading
            await check_not_demo_company(session, current_user.tenant_id)

            # Continue with upload logic...
        ```
    """
    # Query company to check is_demo flag
    result = await session.execute(
        select(Company.is_demo).where(Company.id == company_id)
    )
    is_demo = result.scalar_one_or_none()

    if is_demo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empresa no encontrada",
        )

    if is_demo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Esta es una cuenta de demostración. Crea una empresa real para subir archivos CSV.",
        )


def is_demo_company(company: Company) -> bool:
    """
    Simple check if company object is a demo company.

    Args:
        company: Company - Company object

    Returns:
        bool: True if demo company, False otherwise
    """
    return company.is_demo
