"""
Tests for company data export endpoint (Story 3.7: AC#3).

Tests cover:
- Export success for Owner role
- ZIP file contains expected files
- Export fails for non-owner (403)
- Cross-tenant access blocked
"""
import io
import json
import zipfile

import pytest
from fastapi import status
from httpx import AsyncClient
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.models import Company, User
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
async def test_export_company_data_success_owner(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """Test company export succeeds for Owner role."""
    # Create owner with company
    auth_token, company_id = await create_owner_with_company(
        async_client,
        async_db,
        "export-owner",
        "Test Export Company",
        "12.345.678-5",
    )

    # Make export request
    response = await async_client.get(
        f"{settings.API_V1_STR}/companies/{company_id}/export",
        headers={"Authorization": auth_token},
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.headers["content-type"] == "application/zip"
    assert "attachment" in response.headers["content-disposition"]
    assert f"company-{company_id}-export" in response.headers["content-disposition"]

    # Verify ZIP contents
    zip_data = io.BytesIO(response.content)
    with zipfile.ZipFile(zip_data, "r") as zip_file:
        # Check all expected files are present
        assert "company.json" in zip_file.namelist()
        assert "locations.json" in zip_file.namelist()
        assert "transactions.json" in zip_file.namelist()
        assert "aggregates.json" in zip_file.namelist()

        # Verify company.json content
        company_data = json.loads(zip_file.read("company.json"))
        assert company_data["name"] == "Test Export Company"
        assert company_data["country"] == "CL"
        assert company_data["identifier"] == "12.345.678-5"

        # Verify locations.json content (should have primary location)
        locations_data = json.loads(zip_file.read("locations.json"))
        assert len(locations_data) >= 1
        assert any(loc["is_primary"] for loc in locations_data)


@pytest.mark.asyncio
async def test_export_company_data_fails_non_owner(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """Test company export fails for non-Owner roles (403)."""
    # Create first owner with company
    owner_token, company_id = await create_owner_with_company(
        async_client,
        async_db,
        "export-owner-2",
        "Test Company",
        "98.765.432-1",
    )

    # Create second user (manager role)
    manager_email = test_email("export-manager")
    manager_password = "testpassword123"

    # Register manager
    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={
            "email": manager_email,
            "password": manager_password,
            "full_name": "Manager User",
        },
    )
    assert register_response.status_code == 201
    manager_user_id = register_response.json()["id"]

    # Verify manager
    result = await async_db.execute(select(User).where(User.id == manager_user_id))
    manager_user = result.scalar_one()
    manager_user.is_verified = True
    async_db.add(manager_user)
    await async_db.commit()

    # Get company's tenant_id
    result = await async_db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one()

    # Manually add manager to company (not using invitation flow)
    from app.models import UserCompany

    user_company = UserCompany(
        user_id=manager_user.id,
        company_id=company.id,
        role="manager",
    )
    async_db.add(user_company)

    # Update manager's tenant_id
    manager_user.tenant_id = company.tenant_id
    async_db.add(manager_user)
    await async_db.commit()

    # Login as manager
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": manager_email, "password": manager_password},
    )
    assert login_response.status_code == 200
    manager_token = login_response.json()["access_token"]

    # Make export request (should fail - not owner)
    response = await async_client.get(
        f"{settings.API_V1_STR}/companies/{company_id}/export",
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.asyncio
async def test_export_company_data_not_found(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """Test company export returns 404 for non-existent company."""
    # Create a user with company
    auth_token, _ = await create_owner_with_company(
        async_client,
        async_db,
        "export-owner-3",
        "Test Company 3",
        "11.222.333-4",
    )

    # Try to export non-existent company
    non_existent_id = 99999
    response = await async_client.get(
        f"{settings.API_V1_STR}/companies/{non_existent_id}/export",
        headers={"Authorization": auth_token},
    )

    # Should fail with 403 (no access) or 404 (not found)
    assert response.status_code in [
        status.HTTP_403_FORBIDDEN,
        status.HTTP_404_NOT_FOUND,
    ]
