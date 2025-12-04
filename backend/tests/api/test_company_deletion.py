"""
Tests for company deletion endpoint (Story 3.7: AC#4).

Tests cover:
- Deletion success with correct confirmation name
- Deletion fails with incorrect confirmation name (400)
- Deletion fails for non-owner (403)
- Soft delete sets deleted_at correctly
- Cascade removes user_companies entries
"""
from datetime import datetime

import pytest
from fastapi import status
from httpx import AsyncClient
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.models import Company, User, UserCompany
from tests.utils.utils import test_email


async def create_owner_with_company(
    async_client: AsyncClient,
    async_db: AsyncSession,
    email_prefix: str,
    company_name: str,
    rut: str,
) -> tuple[str, int]:
    """Helper to create owner user with company and return (token, company_id)."""
    email = test_email(email_prefix)
    password = "testpassword123"

    # Register user
    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password, "full_name": "Test User"},
    )
    assert register_response.status_code == 201
    user_id = register_response.json()["id"]

    # Verify user
    result = await async_db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Login
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create company
    company_response = await async_client.post(
        f"{settings.API_V1_STR}/companies",
        json={
            "name": company_name,
            "country": "CL",
            "identifier": rut,
            "industry": "Restaurant",
            "timezone": "America/Santiago",
        },
        headers=headers,
    )
    assert company_response.status_code == 201
    company_id = company_response.json()["data"]["id"]

    return headers["Authorization"], company_id


@pytest.mark.asyncio
async def test_delete_company_success_with_confirmation(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """Test company deletion succeeds with correct confirmation name."""
    company_name = "Test Delete Company"

    # Create owner with company
    auth_token, company_id = await create_owner_with_company(
        async_client,
        async_db,
        "delete-owner",
        company_name,
        "11.111.111-1",
    )

    # Delete request with correct confirmation name
    response = await async_client.delete(
        f"{settings.API_V1_STR}/companies/{company_id}",
        json={"confirmation_name": company_name},
        headers={"Authorization": auth_token},
    )

    assert response.status_code == status.HTTP_204_NO_CONTENT

    # Verify soft delete
    result = await async_db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()
    assert company is not None
    assert company.deleted_at is not None
    assert isinstance(company.deleted_at, datetime)

    # Verify user_companies removed
    result = await async_db.execute(
        select(UserCompany).where(UserCompany.company_id == company_id)
    )
    user_companies = result.scalars().all()
    assert len(user_companies) == 0


@pytest.mark.asyncio
async def test_delete_company_fails_wrong_confirmation_name(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """Test company deletion fails with incorrect confirmation name (400)."""
    company_name = "Test Company"

    # Create owner with company
    auth_token, company_id = await create_owner_with_company(
        async_client,
        async_db,
        "delete-owner-2",
        company_name,
        "22.222.222-2",
    )

    # Delete request with WRONG confirmation name
    response = await async_client.delete(
        f"{settings.API_V1_STR}/companies/{company_id}",
        json={"confirmation_name": "Wrong Company Name"},
        headers={"Authorization": auth_token},
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "no coincide" in response.json()["detail"].lower()

    # Verify company NOT deleted
    result = await async_db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()
    assert company is not None
    assert company.deleted_at is None


@pytest.mark.asyncio
async def test_delete_company_fails_non_owner(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """Test company deletion fails for non-Owner roles (403)."""
    company_name = "Test Company"

    # Create owner with company
    owner_token, company_id = await create_owner_with_company(
        async_client,
        async_db,
        "delete-owner-3",
        company_name,
        "33.333.333-3",
    )

    # Create second user (analyst role)
    analyst_email = test_email("delete-analyst")
    analyst_password = "testpassword123"

    # Register analyst
    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={
            "email": analyst_email,
            "password": analyst_password,
            "full_name": "Analyst User",
        },
    )
    assert register_response.status_code == 201
    analyst_user_id = register_response.json()["id"]

    # Verify analyst
    result = await async_db.execute(select(User).where(User.id == analyst_user_id))
    analyst_user = result.scalar_one()
    analyst_user.is_verified = True
    async_db.add(analyst_user)
    await async_db.commit()

    # Get company's tenant_id
    result = await async_db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one()

    # Manually add analyst to company (not using invitation flow)
    user_company = UserCompany(
        user_id=analyst_user.id,
        company_id=company.id,
        role="analyst",
    )
    async_db.add(user_company)

    # Update analyst's tenant_id
    analyst_user.tenant_id = company.tenant_id
    async_db.add(analyst_user)
    await async_db.commit()

    # Login as analyst
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": analyst_email, "password": analyst_password},
    )
    assert login_response.status_code == 200
    analyst_token = login_response.json()["access_token"]

    # Delete request (should fail - not owner)
    response = await async_client.delete(
        f"{settings.API_V1_STR}/companies/{company_id}",
        json={"confirmation_name": company_name},
        headers={"Authorization": f"Bearer {analyst_token}"},
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN
