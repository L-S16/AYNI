"""
Tests for Story 3.5: Company Settings Management

Tests cover:
- AC#1: Get company settings
- AC#2: Update company settings (partial updates)
- AC#3: Display immutable identifier (RUT)
- AC#4: Owner-only access for updates
"""

import pytest
from httpx import AsyncClient
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models import Company, User, UserCompany, UserRole


class TestGetCompanySettings:
    """Tests for GET /companies/{company_id} endpoint"""

    @pytest.mark.asyncio
    async def test_get_company_as_owner(
        self,
        client: AsyncClient,
        normal_user_token_headers: dict[str, str],
        db_session: AsyncSession,
    ):
        """AC#1: Owner can retrieve company settings"""
        # Get the user's company
        user_id = (
            await db_session.execute(
                select(User.id).where(User.email == "test@example.com")
            )
        ).scalar_one()
        user_company = (
            await db_session.execute(
                select(UserCompany).where(UserCompany.user_id == user_id)
            )
        ).scalar_one()

        response = await client.get(
            f"/companies/{user_company.company_id}",
            headers=normal_user_token_headers,
        )

        assert response.status_code == 200
        data = response.json()

        # Verify all settings fields are present
        assert "id" in data
        assert "name" in data
        assert "country" in data
        assert "identifier" in data  # AC#3: RUT visible but immutable
        assert "timezone" in data
        assert "currency" in data  # Story 3.5 new field
        assert "fiscal_year_start" in data  # Story 3.5 new field
        assert data["currency"] == "CLP"  # Default value
        assert data["fiscal_year_start"] == 1  # Default value (January)

    @pytest.mark.asyncio
    async def test_get_company_not_found(
        self, client: AsyncClient, normal_user_token_headers: dict[str, str]
    ):
        """GET company with invalid ID returns 404"""
        response = await client.get(
            "/companies/99999", headers=normal_user_token_headers
        )

        assert response.status_code == 404
        assert "no encontrada" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_get_company_no_access(
        self,
        client: AsyncClient,
        normal_user_token_headers: dict[str, str],
        db_session: AsyncSession,
    ):
        """GET company user doesn't have access to returns 403"""
        # Create a company that doesn't belong to this user
        from app.models import Tenant

        tenant = Tenant()
        db_session.add(tenant)
        await db_session.flush()

        other_company = Company(
            tenant_id=tenant.id,
            name="Other Company",
            country="CL",
            identifier="12.345.678-5",
            timezone="America/Santiago",
            currency="CLP",
            fiscal_year_start=1,
        )
        db_session.add(other_company)
        await db_session.commit()

        response = await client.get(
            f"/companies/{other_company.id}", headers=normal_user_token_headers
        )

        assert response.status_code == 403
        assert "no tienes acceso" in response.json()["detail"].lower()


class TestUpdateCompanySettings:
    """Tests for PUT /companies/{company_id} endpoint"""

    @pytest.mark.asyncio
    async def test_update_company_name(
        self,
        client: AsyncClient,
        normal_user_token_headers: dict[str, str],
        db_session: AsyncSession,
    ):
        """AC#2: Owner can update company name"""
        # Get the user's company
        user_id = (
            await db_session.execute(
                select(User.id).where(User.email == "test@example.com")
            )
        ).scalar_one()
        user_company = (
            await db_session.execute(
                select(UserCompany).where(UserCompany.user_id == user_id)
            )
        ).scalar_one()

        response = await client.put(
            f"/companies/{user_company.company_id}",
            headers=normal_user_token_headers,
            json={"name": "Updated Company Name"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Company Name"

        # Verify in database
        company = (
            await db_session.execute(
                select(Company).where(Company.id == user_company.company_id)
            )
        ).scalar_one()
        assert company.name == "Updated Company Name"

    @pytest.mark.asyncio
    async def test_update_currency_and_fiscal_year(
        self,
        client: AsyncClient,
        normal_user_token_headers: dict[str, str],
        db_session: AsyncSession,
    ):
        """AC#2: Owner can update currency and fiscal_year_start"""
        user_id = (
            await db_session.execute(
                select(User.id).where(User.email == "test@example.com")
            )
        ).scalar_one()
        user_company = (
            await db_session.execute(
                select(UserCompany).where(UserCompany.user_id == user_id)
            )
        ).scalar_one()

        response = await client.put(
            f"/companies/{user_company.company_id}",
            headers=normal_user_token_headers,
            json={"currency": "USD", "fiscal_year_start": 4},  # April
        )

        assert response.status_code == 200
        data = response.json()
        assert data["currency"] == "USD"
        assert data["fiscal_year_start"] == 4

    @pytest.mark.asyncio
    async def test_update_partial_fields(
        self,
        client: AsyncClient,
        normal_user_token_headers: dict[str, str],
        db_session: AsyncSession,
    ):
        """AC#2: Partial updates (only provided fields are updated)"""
        user_id = (
            await db_session.execute(
                select(User.id).where(User.email == "test@example.com")
            )
        ).scalar_one()
        user_company = (
            await db_session.execute(
                select(UserCompany).where(UserCompany.user_id == user_id)
            )
        ).scalar_one()

        # Get current values
        company_before = (
            await db_session.execute(
                select(Company).where(Company.id == user_company.company_id)
            )
        ).scalar_one()
        original_timezone = company_before.timezone

        # Update only industry
        response = await client.put(
            f"/companies/{user_company.company_id}",
            headers=normal_user_token_headers,
            json={"industry": "Electronics"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["industry"] == "Electronics"
        assert data["timezone"] == original_timezone  # Unchanged

    @pytest.mark.asyncio
    async def test_update_invalid_currency(
        self,
        client: AsyncClient,
        normal_user_token_headers: dict[str, str],
        db_session: AsyncSession,
    ):
        """Invalid currency returns 422 validation error"""
        user_id = (
            await db_session.execute(
                select(User.id).where(User.email == "test@example.com")
            )
        ).scalar_one()
        user_company = (
            await db_session.execute(
                select(UserCompany).where(UserCompany.user_id == user_id)
            )
        ).scalar_one()

        response = await client.put(
            f"/companies/{user_company.company_id}",
            headers=normal_user_token_headers,
            json={"currency": "INVALID"},
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_update_invalid_fiscal_year_start(
        self,
        client: AsyncClient,
        normal_user_token_headers: dict[str, str],
        db_session: AsyncSession,
    ):
        """Invalid fiscal_year_start (out of range 1-12) returns 422"""
        user_id = (
            await db_session.execute(
                select(User.id).where(User.email == "test@example.com")
            )
        ).scalar_one()
        user_company = (
            await db_session.execute(
                select(UserCompany).where(UserCompany.user_id == user_id)
            )
        ).scalar_one()

        response = await client.put(
            f"/companies/{user_company.company_id}",
            headers=normal_user_token_headers,
            json={"fiscal_year_start": 13},  # Invalid: must be 1-12
        )

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_update_company_not_owner(
        self,
        client: AsyncClient,
        normal_user_token_headers: dict[str, str],
        db_session: AsyncSession,
    ):
        """AC#4: Non-owner cannot update company settings (403)"""
        # Create a company where user is Manager, not Owner
        user_id = (
            await db_session.execute(
                select(User.id).where(User.email == "test@example.com")
            )
        ).scalar_one()

        from app.models import Tenant

        tenant = Tenant()
        db_session.add(tenant)
        await db_session.flush()

        other_company = Company(
            tenant_id=tenant.id,
            name="Other Company",
            country="CL",
            identifier="11.111.111-1",
            timezone="America/Santiago",
            currency="CLP",
            fiscal_year_start=1,
        )
        db_session.add(other_company)
        await db_session.flush()

        # Add user as Manager (not Owner)
        user_company = UserCompany(
            user_id=user_id, company_id=other_company.id, role=UserRole.MANAGER
        )
        db_session.add(user_company)
        await db_session.commit()

        response = await client.put(
            f"/companies/{other_company.id}",
            headers=normal_user_token_headers,
            json={"name": "Unauthorized Update"},
        )

        assert response.status_code == 403
        assert "propietario" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_update_company_not_found(
        self, client: AsyncClient, normal_user_token_headers: dict[str, str]
    ):
        """Update non-existent company returns 404"""
        response = await client.put(
            "/companies/99999",
            headers=normal_user_token_headers,
            json={"name": "Should Not Work"},
        )

        assert response.status_code == 404
