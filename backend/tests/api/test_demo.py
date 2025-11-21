"""
Tests for demo company creation API endpoints (Story 3.2)
"""

import pytest
from fastapi import status
from httpx import AsyncClient
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models import Company, Location, Transaction, User


@pytest.mark.asyncio
async def test_demo_status_not_created(
    client: AsyncClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """
    AC#1: Demo status returns demo_created=False for new users
    """
    response = await client.get(
        "/api/v1/demo/demo-status",
        headers=normal_user_token_headers,
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "success"
    assert data["data"]["demo_created"] is False


@pytest.mark.asyncio
async def test_create_demo_company_restaurant(
    client: AsyncClient,
    normal_user_token_headers: dict[str, str],
    session: AsyncSession,
) -> None:
    """
    AC#2, AC#3, AC#4: Create demo company with Restaurant industry
    - Creates company with is_demo=TRUE
    - Creates 3 locations
    - Generates ~10,000 synthetic transactions
    """
    response = await client.post(
        "/api/v1/demo/create?industry=Restaurant",
        headers=normal_user_token_headers,
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()

    # Verify response structure
    assert data["status"] == "success"
    assert "access_token" in data
    assert "refresh_token" in data

    company_data = data["data"]["company"]
    assert company_data["name"] == "Demo - Restaurant"
    assert company_data["industry"] == "Restaurant"
    assert company_data["is_demo"] is True
    assert company_data["country"] == "CL"

    # AC#3: Verify 3 locations created
    locations = data["data"]["locations"]
    assert len(locations) == 3
    assert any(loc["is_primary"] for loc in locations)
    assert locations[0]["name"] == "Demo - Restaurant - Casa Matriz"

    # AC#4: Verify transactions generated
    transaction_count = data["data"]["transaction_count"]
    assert transaction_count > 8000  # Allow for some filtering
    assert transaction_count <= 12000  # Reasonable upper bound

    # Verify database state
    company_id = company_data["id"]

    # Check company in DB
    result = await session.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one()
    assert company.is_demo is True
    assert company.industry == "Restaurant"

    # Check locations in DB
    result = await session.execute(
        select(Location).where(Location.company_id == company_id)
    )
    db_locations = result.scalars().all()
    assert len(db_locations) == 3

    # Check transactions in DB
    result = await session.execute(
        select(Transaction).where(Transaction.company_id == company_id)
    )
    db_transactions = result.scalars().all()
    assert len(db_transactions) == transaction_count


@pytest.mark.asyncio
async def test_create_demo_company_invalid_industry(
    client: AsyncClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """
    AC#2: Invalid industry returns 400 error
    """
    response = await client.post(
        "/api/v1/demo/create?industry=InvalidIndustry",
        headers=normal_user_token_headers,
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert "Invalid industry" in data["detail"]


@pytest.mark.asyncio
async def test_create_demo_company_already_created(
    client: AsyncClient,
    session: AsyncSession,
    normal_user_token_headers: dict[str, str],
) -> None:
    """
    AC#2: User cannot create multiple demo companies
    """
    # Create first demo
    response1 = await client.post(
        "/api/v1/demo/create?industry=Distributor",
        headers=normal_user_token_headers,
    )
    assert response1.status_code == status.HTTP_200_OK

    # Try to create second demo
    response2 = await client.post(
        "/api/v1/demo/create?industry=Clothing",
        headers=normal_user_token_headers,
    )
    assert response2.status_code == status.HTTP_400_BAD_REQUEST
    data = response2.json()
    assert "already created" in data["detail"].lower()


@pytest.mark.asyncio
async def test_demo_status_after_creation(
    client: AsyncClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """
    AC#1: Demo status returns demo_created=True after creation
    """
    # Create demo
    await client.post(
        "/api/v1/demo/create?industry=Electronics",
        headers=normal_user_token_headers,
    )

    # Check status
    response = await client.get(
        "/api/v1/demo/demo-status",
        headers=normal_user_token_headers,
    )
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["data"]["demo_created"] is True
    assert data["data"]["has_companies"] is True


@pytest.mark.asyncio
async def test_demo_company_user_flag_updated(
    client: AsyncClient,
    session: AsyncSession,
    normal_user_token_headers: dict[str, str],
) -> None:
    """
    AC#1: User.demo_created flag is set to TRUE after demo creation
    """
    # Get user email from token
    from app.core.security import decode_token

    token = normal_user_token_headers["Authorization"].split(" ")[1]
    payload = decode_token(token)
    user_email = payload.get("email")

    # Create demo
    await client.post(
        "/api/v1/demo/create?industry=Medical",
        headers=normal_user_token_headers,
    )

    # Check user flag in database
    result = await session.execute(select(User).where(User.email == user_email))
    user = result.scalar_one()
    assert user.demo_created is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "industry",
    [
        "Restaurant",
        "Distributor",
        "Clothing",
        "Electronics",
        "Medical",
    ],
)
async def test_create_demo_all_industries(
    industry: str,
    client: AsyncClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    """
    AC#2: All 5 industries can create demo companies successfully
    """
    response = await client.post(
        f"/api/v1/demo/create?industry={industry}",
        headers=normal_user_token_headers,
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["data"]["company"]["industry"] == industry
    assert data["data"]["company"]["name"] == f"Demo - {industry}"
