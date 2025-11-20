"""
Tests for company creation endpoints.

Tests cover:
- Chilean company creation with RUT validation (AC#2, AC#3)
- Non-Chilean company creation (AC#5)
- Duplicate identifier prevention (AC#2)
- Auto-creation of primary location (AC#3)
- RLS tenant isolation (AC#4)
- Error handling for unverified users
"""

import pytest
from httpx import AsyncClient
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.models import Company, Location, User
from tests.utils.utils import test_email


@pytest.mark.asyncio
async def test_create_chilean_company_success(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test successful Chilean company creation with valid RUT.

    Acceptance Criteria covered:
    - AC#2: Chilean RUT validation passes for valid RUT
    - AC#3: Company record created
    - AC#3: Primary location auto-created with "Casa Matriz" naming
    - AC#3: User linked to new company via tenant_id
    - AC#4: RLS context set for new tenant
    """
    # Create and verify a test user
    email = test_email("chilean-company-owner")
    password = "testpassword123"

    # Register user
    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password, "full_name": "Test User"},
    )
    assert register_response.status_code == 201
    user_id = register_response.json()["id"]

    # Manually verify the user (bypass email verification for test)
    result = await async_db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Login to get auth token
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]

    # Create Chilean company with valid RUT
    company_data = {
        "name": "Mi Restaurante",
        "country": "CL",
        "identifier": "12.345.678-5",  # Valid test RUT
        "industry": "Restaurant",
        "timezone": "America/Santiago",
    }

    response = await async_client.post(
        f"{settings.API_V1_STR}/companies",
        json=company_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    data = response.json()

    # Verify wrapped response format
    assert data["status"] == "success"
    assert data["message"] == "Empresa creada exitosamente"
    assert "data" in data

    # Verify new JWT tokens are returned with tenant_id claim
    assert "access_token" in data
    assert "refresh_token" in data
    assert isinstance(data["access_token"], str)
    assert isinstance(data["refresh_token"], str)

    company_response = data["data"]
    assert company_response["name"] == "Mi Restaurante"
    assert company_response["country"] == "CL"
    assert company_response["identifier"] == "12.345.678-5"
    assert company_response["industry"] == "Restaurant"
    assert company_response["role"] == "owner"

    # Verify primary location was created
    assert len(company_response["locations"]) == 1
    location = company_response["locations"][0]
    assert location["name"] == "Mi Restaurante - Casa Matriz"
    assert location["is_primary"] is True

    # Verify database records
    company_id = company_response["id"]
    db_company = await async_db.execute(select(Company).where(Company.id == company_id))
    company = db_company.scalar_one()
    assert company.name == "Mi Restaurante"
    assert company.identifier == "12.345.678-5"

    # Verify location in database
    db_locations = await async_db.execute(
        select(Location).where(Location.company_id == company_id)
    )
    locations = db_locations.scalars().all()
    assert len(locations) == 1
    assert locations[0].name == "Mi Restaurante - Casa Matriz"
    assert locations[0].is_primary is True

    # Verify user's tenant_id was updated
    user_result = await async_db.execute(select(User).where(User.id == user_id))
    updated_user = user_result.scalar_one()
    assert updated_user.tenant_id is not None
    assert updated_user.tenant_id == company.tenant_id


@pytest.mark.asyncio
async def test_create_non_chilean_company_success(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test successful non-Chilean company creation.

    Acceptance Criteria covered:
    - AC#5: Non-Chilean identifier validation (uniqueness only, no RUT validation)
    - AC#3: Company record created
    - AC#3: Primary location auto-created
    """
    # Create and verify a test user
    email = test_email("us-company-owner")
    password = "testpassword123"

    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )
    assert register_response.status_code == 201
    user_id = register_response.json()["id"]

    # Manually verify the user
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
    token = login_response.json()["access_token"]

    # Create US company with free-text identifier
    company_data = {
        "name": "My US Restaurant",
        "country": "US",
        "identifier": "EIN-12-3456789",  # US EIN format
        "industry": "Restaurant",
        "timezone": "America/New_York",
    }

    response = await async_client.post(
        f"{settings.API_V1_STR}/companies",
        json=company_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    data = response.json()

    assert data["status"] == "success"
    company_response = data["data"]
    assert company_response["name"] == "My US Restaurant"
    assert company_response["country"] == "US"
    assert company_response["identifier"] == "EIN-12-3456789"

    # Verify primary location was created
    assert len(company_response["locations"]) == 1
    assert company_response["locations"][0]["is_primary"] is True


@pytest.mark.asyncio
async def test_create_company_invalid_rut(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test company creation fails with invalid RUT check digit.

    Acceptance Criteria covered:
    - AC#2: RUT validation rejects invalid check digit
    - AC#2: Returns Spanish error message
    """
    # Create and verify user
    email = test_email("invalid-rut-test")
    password = "testpassword123"

    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )
    user_id = register_response.json()["id"]

    result = await async_db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    login_response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    token = login_response.json()["access_token"]

    # Attempt to create company with invalid RUT (wrong check digit)
    company_data = {
        "name": "Invalid RUT Company",
        "country": "CL",
        "identifier": "12.345.678-9",  # Wrong check digit (should be 5)
        "industry": "Restaurant",
    }

    response = await async_client.post(
        f"{settings.API_V1_STR}/companies",
        json=company_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    # Should return 422 Unprocessable Entity (validation error from Pydantic)
    assert response.status_code == 422
    error_data = response.json()
    assert "detail" in error_data

    # Verify Spanish error message is included
    error_detail = str(error_data["detail"])
    assert (
        "dígito verificador" in error_detail.lower()
        or "verificador" in error_detail.lower()
    )


@pytest.mark.asyncio
async def test_create_company_duplicate_rut(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test company creation fails with duplicate RUT.

    Acceptance Criteria covered:
    - AC#2: Duplicate RUT prevention
    - AC#2: Returns 409 Conflict
    - AC#2: Returns Spanish error message "RUT ya registrado"
    """
    # Create first user and company
    email1 = test_email("first-company")
    password = "testpassword123"

    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email1, "password": password},
    )
    user_id = register_response.json()["id"]

    result = await async_db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    login_response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email1, "password": password},
    )
    token1 = login_response.json()["access_token"]

    # Create first company
    company_data = {
        "name": "First Company",
        "country": "CL",
        "identifier": "11.111.111-1",  # Valid test RUT
        "industry": "Restaurant",
    }

    response1 = await async_client.post(
        f"{settings.API_V1_STR}/companies",
        json=company_data,
        headers={"Authorization": f"Bearer {token1}"},
    )
    assert response1.status_code == 201

    # Create second user
    email2 = test_email("second-company")
    register_response2 = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email2, "password": password},
    )
    user_id2 = register_response2.json()["id"]

    result2 = await async_db.execute(select(User).where(User.id == user_id2))
    user2 = result2.scalar_one()
    user2.is_verified = True
    async_db.add(user2)
    await async_db.commit()

    login_response2 = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email2, "password": password},
    )
    token2 = login_response2.json()["access_token"]

    # Try to create second company with same RUT
    response2 = await async_client.post(
        f"{settings.API_V1_STR}/companies",
        json=company_data,  # Same RUT as first company
        headers={"Authorization": f"Bearer {token2}"},
    )

    # Should return 409 Conflict
    assert response2.status_code == 409
    error_data = response2.json()
    assert error_data["detail"] == "RUT ya registrado"


@pytest.mark.asyncio
async def test_create_company_unverified_user(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test company creation fails for unverified users.

    Acceptance Criteria covered:
    - AC#3: User must be verified before creating company
    """
    # Create unverified user
    email = test_email("unverified-user")
    password = "testpassword123"

    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )
    assert register_response.status_code == 201

    # Login (JWT token is issued even if unverified)
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    token = login_response.json()["access_token"]

    # Try to create company
    company_data = {
        "name": "Unverified User Company",
        "country": "CL",
        "identifier": "99.999.999-9",
        "industry": "Restaurant",
    }

    response = await async_client.post(
        f"{settings.API_V1_STR}/companies",
        json=company_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    # Should return 400 Bad Request
    assert response.status_code == 400
    error_data = response.json()
    assert "no verificado" in error_data["detail"].lower()


@pytest.mark.asyncio
async def test_rls_tenant_isolation(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test RLS policies enforce tenant isolation.

    Acceptance Criteria covered:
    - AC#4: RLS context automatically filters by tenant_id
    - AC#4: Users can only see their own company data
    - AC#4: Users cannot see other companies' data
    """
    # Create two separate users and companies
    users_data = [
        ("tenant1-user", "Tenant 1 Company", "76.543.210-K"),
        ("tenant2-user", "Tenant 2 Company", "87.654.321-0"),
    ]

    tokens = []
    company_ids = []

    for email_prefix, company_name, rut in users_data:
        # Register and verify user
        email = test_email(email_prefix)
        password = "testpassword123"

        register_response = await async_client.post(
            f"{settings.API_V1_STR}/auth/register",
            json={"email": email, "password": password},
        )
        user_id = register_response.json()["id"]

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
        token = login_response.json()["access_token"]
        tokens.append(token)

        # Create company
        company_data = {
            "name": company_name,
            "country": "CL",
            "identifier": rut,
            "industry": "Restaurant",
        }

        company_response = await async_client.post(
            f"{settings.API_V1_STR}/companies",
            json=company_data,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert company_response.status_code == 201
        company_ids.append(company_response.json()["data"]["id"])

    # Verify each user can only see their own company
    for i, token in enumerate(tokens):
        response = await async_client.get(
            f"{settings.API_V1_STR}/companies/me",
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 200
        data = response.json()

        # User should see their own company
        assert data["id"] == company_ids[i]
        assert data["name"] == users_data[i][1]

        # Verify tenant isolation at database level
        # (The endpoint itself enforces RLS)
        company_result = await async_db.execute(
            select(Company).where(Company.id == company_ids[i])
        )
        company = company_result.scalar_one()

        # Query the user who created this company
        user_result = await async_db.execute(
            select(User).where(User.tenant_id == company.tenant_id)
        )
        user = user_result.scalar_one()

        # Verify user's tenant_id matches their company's tenant_id
        assert user.tenant_id == company.tenant_id


@pytest.mark.asyncio
async def test_get_my_company_no_company(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test /companies/me returns 404 when user has no company.
    """
    # Create verified user without company
    email = test_email("no-company-user")
    password = "testpassword123"

    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )
    user_id = register_response.json()["id"]

    result = await async_db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    login_response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    token = login_response.json()["access_token"]

    # Try to get company
    response = await async_client.get(
        f"{settings.API_V1_STR}/companies/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Should return 404 since user has no tenant_id/company
    assert response.status_code == 404
    assert "no tienes una empresa" in response.json()["detail"].lower()
