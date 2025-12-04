"""
Company service layer for Story 3.5: Company Settings Management

Handles company CRUD operations including settings management.
"""

from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from app.models import Company, UserCompany, UserRole
from app.schemas.company import CompanyUpdate


class CompanyService:
    """Service for company management operations"""

    @staticmethod
    async def get_company(session, company_id: int) -> Company | None:
        """
        Retrieve company by ID.

        Args:
            session: Database session (async)
            company_id: Company ID to retrieve

        Returns:
            Company object or None if not found

        Note: RLS policy ensures user can only access their companies
        """
        statement = select(Company).where(Company.id == company_id)
        result = await session.execute(statement)
        return result.scalar_one_or_none()

    @staticmethod
    async def update_company(
        session, company_id: int, company_data: CompanyUpdate
    ) -> Company:
        """
        Update company settings.

        Args:
            session: Database session (async)
            company_id: Company ID to update
            company_data: CompanyUpdate schema with new values

        Returns:
            Updated Company object

        Raises:
            ValueError: If company not found
            IntegrityError: If update violates constraints

        Note: Only provided fields are updated (partial update)
        """
        company = await CompanyService.get_company(session, company_id)
        if not company:
            raise ValueError(f"Company {company_id} not found")

        # Update only provided fields (partial update)
        update_data = company_data.model_dump(exclude_unset=True)

        for key, value in update_data.items():
            setattr(company, key, value)

        # Update timestamp
        company.updated_at = datetime.utcnow()

        try:
            session.add(company)
            await session.commit()
            await session.refresh(company)
            return company
        except IntegrityError as e:
            await session.rollback()
            raise IntegrityError(
                "Failed to update company: constraint violation", params=None, orig=e
            )

    @staticmethod
    async def verify_user_is_owner(session, user_id: str, company_id: int) -> bool:
        """
        Verify that user has Owner role for the specified company.

        Args:
            session: Database session (async)
            user_id: User ID (UUID)
            company_id: Company ID

        Returns:
            True if user is Owner, False otherwise
        """
        statement = select(UserCompany).where(
            UserCompany.user_id == user_id,
            UserCompany.company_id == company_id,
            UserCompany.role == UserRole.OWNER,
        )
        result = await session.execute(statement)
        user_company = result.scalar_one_or_none()
        return user_company is not None
