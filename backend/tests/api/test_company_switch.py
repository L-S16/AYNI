"""
Tests for company switch endpoints (Story 3.4).

Coverage:
- GET /api/v1/companies/my-companies - List all companies for user
- POST /api/v1/companies/switch - Switch active company context
- RLS isolation after company switch
- JWT validation with tenant_id updates
"""

from datetime import timedelta

import pytest
from httpx import AsyncClient
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token
from app.models import Company, Location, Tenant, User, UserCompany, UserRole


def get_auth_headers(user: User) -> dict[str, str]:
    """Create auth headers for a user."""
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=str(user.id),
        expires_delta=access_token_expires,
        tenant_id=user.tenant_id,
        role=user.role.value,
        email=user.email,
    )
    return {"Authorization": f"Bearer {access_token}"}


class TestListMyCompanies:
    """Tests for GET /api/v1/companies/my-companies endpoint (AC#2, AC#5)."""

    @pytest.mark.asyncio
    async def test_list_companies_for_multi_company_user(
        self,
        async_client: AsyncClient,
        async_db: AsyncSession,
        owner_user: User,
        tenant: Tenant,
    ):
        """Test returns all companies where user has any role with correct details."""
        # Create additional companies
        company2 = Company(
            name="Company Two",
            tenant_id=2,
            rut="22222222-2",
            business_name="Company Two SA",
        )
        async_db.add(company2)
        await async_db.commit()
        await async_db.refresh(company2)

        # Grant owner_user access to company2
        async_db.add(
            UserCompany(
                user_id=owner_user.id, company_id=company2.id, role=UserRole.MANAGER
            )
        )
        await async_db.commit()

        # Add locations to companies (company2 gets 3 locations for testing)
        for i in range(3):
            async_db.add(
                Location(
                    name=f"Location {i+1}",
                    company_id=company2.id,
                    address=f"Address {i+1}",
                )
            )
        await async_db.commit()

        # Make request
        headers = get_auth_headers(owner_user)
        response = await async_client.get(
            "/api/v1/companies/my-companies", headers=headers
        )

        # Assert response
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert len(data["data"]) >= 1  # At least the owner's company

        # Find company2 in response
        company2_data = next((c for c in data["data"] if c["id"] == company2.id), None)
        assert company2_data is not None
        assert company2_data["name"] == "Company Two"
        assert company2_data["role"] == "Manager"
        assert company2_data["location_count"] == 3

    @pytest.mark.asyncio
    async def test_list_companies_requires_authentication(
        self, async_client: AsyncClient
    ):
        """Test endpoint returns 401 without authentication."""
        response = await async_client.get("/api/v1/companies/my-companies")
        assert response.status_code == 401


class TestSwitchCompany:
    """Tests for POST /api/v1/companies/switch endpoint (AC#3, AC#6)."""

    @pytest.mark.asyncio
    async def test_switch_company_success_with_new_jwt(
        self, async_client: AsyncClient, async_db: AsyncSession, owner_user: User
    ):
        """Test successful company switch returns new JWT with updated tenant_id."""
        # Create second company
        company2 = Company(
            name="Target Company",
            tenant_id=100,
            rut="99999999-9",
            business_name="Target SA",
        )
        async_db.add(company2)
        await async_db.commit()
        await async_db.refresh(company2)

        # Grant user access to company2
        async_db.add(
            UserCompany(
                user_id=owner_user.id, company_id=company2.id, role=UserRole.MANAGER
            )
        )
        await async_db.commit()

        # Switch to company2
        headers = get_auth_headers(owner_user)
        response = await async_client.post(
            "/api/v1/companies/switch",
            headers=headers,
            json={"company_id": company2.id},
        )

        # Assert response
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "access_token" in data["data"]
        assert data["data"]["token_type"] == "bearer"

        # Verify new JWT contains updated tenant_id
        from jose import jwt

        token = data["data"]["access_token"]
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        assert payload["tenant_id"] == company2.tenant_id
        assert payload["sub"] == str(owner_user.id)

    @pytest.mark.asyncio
    async def test_switch_company_403_when_user_has_no_access(
        self, async_client: AsyncClient, async_db: AsyncSession, owner_user: User
    ):
        """Test returns 403 when user has no access to target company."""
        # Create company without user access
        company_no_access = Company(
            name="No Access Company",
            tenant_id=200,
            rut="10101010-1",
            business_name="No Access SA",
        )
        async_db.add(company_no_access)
        await async_db.commit()
        await async_db.refresh(company_no_access)

        # Try to switch (should fail)
        headers = get_auth_headers(owner_user)
        response = await async_client.post(
            "/api/v1/companies/switch",
            headers=headers,
            json={"company_id": company_no_access.id},
        )

        # Assert 403
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_switch_company_requires_authentication(
        self, async_client: AsyncClient
    ):
        """Test endpoint returns 401 without authentication."""
        response = await async_client.post(
            "/api/v1/companies/switch", json={"company_id": 1}
        )
        assert response.status_code == 401


class TestRLSIsolationAfterSwitch:
    """Tests for RLS context isolation after company switch (AC#6)."""

    @pytest.mark.asyncio
    async def test_rls_isolation_after_switch(
        self, async_client: AsyncClient, async_db: AsyncSession, owner_user: User
    ):
        """
        Test data isolation after company switch.

        Scenario:
        1. User has access to Company A and Company B
        2. Company A has 2 locations, Company B has 3 locations
        3. Switch to A → sees only 2 locations
        4. Switch to B → sees only 3 locations
        """
        # Create Company A
        company_a = Company(
            name="Company A",
            tenant_id=1001,
            rut="11111111-1",
            business_name="Company A SA",
        )
        async_db.add(company_a)
        await async_db.commit()
        await async_db.refresh(company_a)

        # Create Company B
        company_b = Company(
            name="Company B",
            tenant_id=1002,
            rut="22222222-2",
            business_name="Company B SA",
        )
        async_db.add(company_b)
        await async_db.commit()
        await async_db.refresh(company_b)

        # Grant user access to both
        async_db.add_all(
            [
                UserCompany(
                    user_id=owner_user.id, company_id=company_a.id, role=UserRole.OWNER
                ),
                UserCompany(
                    user_id=owner_user.id, company_id=company_b.id, role=UserRole.OWNER
                ),
            ]
        )
        await async_db.commit()

        # Add locations to Company A (2 locations)
        for i in range(2):
            async_db.add(
                Location(
                    name=f"A-Loc-{i+1}",
                    company_id=company_a.id,
                    address=f"Address A{i+1}",
                )
            )

        # Add locations to Company B (3 locations)
        for i in range(3):
            async_db.add(
                Location(
                    name=f"B-Loc-{i+1}",
                    company_id=company_b.id,
                    address=f"Address B{i+1}",
                )
            )

        await async_db.commit()

        # Switch to Company A
        headers_init = get_auth_headers(owner_user)
        switch_response_a = await async_client.post(
            "/api/v1/companies/switch",
            headers=headers_init,
            json={"company_id": company_a.id},
        )
        assert switch_response_a.status_code == 200
        token_a = switch_response_a.json()["data"]["access_token"]

        # Query locations as Company A - should see only 2
        locations_response_a = await async_client.get(
            "/api/v1/locations/", headers={"Authorization": f"Bearer {token_a}"}
        )
        assert locations_response_a.status_code == 200
        locations_a = locations_response_a.json()["data"]
        assert len(locations_a) == 2
        location_names_a = {loc["name"] for loc in locations_a}
        assert location_names_a == {"A-Loc-1", "A-Loc-2"}

        # Switch to Company B
        switch_response_b = await async_client.post(
            "/api/v1/companies/switch",
            headers={"Authorization": f"Bearer {token_a}"},
            json={"company_id": company_b.id},
        )
        assert switch_response_b.status_code == 200
        token_b = switch_response_b.json()["data"]["access_token"]

        # Query locations as Company B - should see only 3
        locations_response_b = await async_client.get(
            "/api/v1/locations/", headers={"Authorization": f"Bearer {token_b}"}
        )
        assert locations_response_b.status_code == 200
        locations_b = locations_response_b.json()["data"]
        assert len(locations_b) == 3
        location_names_b = {loc["name"] for loc in locations_b}
        assert location_names_b == {"B-Loc-1", "B-Loc-2", "B-Loc-3"}
